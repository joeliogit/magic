// ============================================================
// Magic Wand — Filtros IMU
// Kalman, Paso Alto, Complementario, Media Móvil
// ============================================================
#pragma once
#include <Arduino.h>
#include <math.h>

// ────────────────────────────────────────────────────────────
// Filtro de Kalman (1D) para ángulo + sesgo del giroscopio
// Basado en el filtro de Kalman de Kristian Lauszus
// ────────────────────────────────────────────────────────────
class KalmanFilter {
public:
  float Q_angle;   // Ruido del proceso para el ángulo
  float Q_bias;    // Ruido del proceso para el sesgo del giroscopio
  float R_measure; // Ruido de medición

  float angle;     // Ángulo estimado (estado)
  float bias;      // Sesgo del giroscopio estimado
  float P[2][2];   // Matriz de covarianza del error

  void init(float q_angle = 0.001f, float q_bias = 0.003f, float r_measure = 0.03f) {
    Q_angle   = q_angle;
    Q_bias    = q_bias;
    R_measure = r_measure;
    angle = 0.0f;
    bias  = 0.0f;
    P[0][0] = 0.0f; P[0][1] = 0.0f;
    P[1][0] = 0.0f; P[1][1] = 0.0f;
  }

  void reset() {
    angle = 0.0f;
    bias  = 0.0f;
    P[0][0] = 0.0f; P[0][1] = 0.0f;
    P[1][0] = 0.0f; P[1][1] = 0.0f;
  }

  // Actualizar filtro
  // newAngle: ángulo del acelerómetro (medición)
  // newRate:  velocidad angular del giroscopio (°/s)
  // dt:       tiempo entre muestras (segundos)
  float update(float newAngle, float newRate, float dt) {
    // ── Predicción ──
    float rate = newRate - bias;
    angle += dt * rate;

    P[0][0] += dt * (dt * P[1][1] - P[0][1] - P[1][0] + Q_angle);
    P[0][1] -= dt * P[1][1];
    P[1][0] -= dt * P[1][1];
    P[1][1] += Q_bias * dt;

    // ── Corrección ──
    float S = P[0][0] + R_measure;
    float K[2];
    K[0] = P[0][0] / S;
    K[1] = P[1][0] / S;

    float y = newAngle - angle;
    angle += K[0] * y;
    bias  += K[1] * y;

    float P00_temp = P[0][0];
    float P01_temp = P[0][1];

    P[0][0] -= K[0] * P00_temp;
    P[0][1] -= K[0] * P01_temp;
    P[1][0] -= K[1] * P00_temp;
    P[1][1] -= K[1] * P01_temp;

    return angle;
  }
};

// ────────────────────────────────────────────────────────────
// Filtro Pasa-Alto (High-Pass Filter) — Primera orden IIR
// Elimina la componente DC (gravedad) del acelerómetro
// y[n] = alpha * (y[n-1] + x[n] - x[n-1])
// alpha = tau / (tau + dt)
// ────────────────────────────────────────────────────────────
class HighPassFilter {
private:
  float alpha;
  float x_prev;
  float y_prev;
  bool  first;

public:
  void init(float a = 0.9f) {
    alpha  = a;
    x_prev = 0.0f;
    y_prev = 0.0f;
    first  = true;
  }

  void reset() {
    x_prev = 0.0f;
    y_prev = 0.0f;
    first  = true;
  }

  float update(float x) {
    if (first) {
      first  = false;
      x_prev = x;
      y_prev = 0.0f;
      return 0.0f;
    }
    float y = alpha * (y_prev + x - x_prev);
    x_prev  = x;
    y_prev  = y;
    return y;
  }
};

// ────────────────────────────────────────────────────────────
// Filtro Complementario
// Fusiona giroscopio (alta frecuencia) y acelerómetro (baja frecuencia)
// angle = alpha*(angle + gyro*dt) + (1-alpha)*acc_angle
// ────────────────────────────────────────────────────────────
class ComplementaryFilter {
private:
  float alpha;
  float angle;
  bool  first;

public:
  void init(float a = 0.98f) {
    alpha = a;
    angle = 0.0f;
    first = true;
  }

  void reset() {
    angle = 0.0f;
    first = true;
  }

  // acc_angle: ángulo desde acelerómetro (grados)
  // gyro_rate: velocidad angular del eje (°/s)
  // dt: tiempo de muestreo (segundos)
  float update(float acc_angle, float gyro_rate, float dt) {
    if (first) {
      first = false;
      angle = acc_angle;
      return angle;
    }
    angle = alpha * (angle + gyro_rate * dt) + (1.0f - alpha) * acc_angle;
    return angle;
  }
};

// ────────────────────────────────────────────────────────────
// Media Móvil (Moving Average) — Ventana N
// ────────────────────────────────────────────────────────────
template<int N>
class MovingAverage {
private:
  float buffer[N];
  int   idx;
  float sum;
  int   count;

public:
  void init() {
    idx   = 0;
    sum   = 0.0f;
    count = 0;
    for (int i = 0; i < N; i++) buffer[i] = 0.0f;
  }

  void reset() { init(); }

  float update(float x) {
    sum -= buffer[idx];
    buffer[idx] = x;
    sum += x;
    idx = (idx + 1) % N;
    if (count < N) count++;
    return sum / count;
  }
};

// ────────────────────────────────────────────────────────────
// Filtro Pasa-Bajo (Low-Pass) — IIR Primera Orden
// y[n] = alpha * x[n] + (1-alpha) * y[n-1]
// ────────────────────────────────────────────────────────────
class LowPassFilter {
private:
  float alpha;
  float y_prev;
  bool  first;

public:
  void init(float a = 0.1f) {
    alpha  = a;
    y_prev = 0.0f;
    first  = true;
  }

  void reset() {
    y_prev = 0.0f;
    first  = true;
  }

  float update(float x) {
    if (first) {
      first  = false;
      y_prev = x;
      return x;
    }
    float y = alpha * x + (1.0f - alpha) * y_prev;
    y_prev  = y;
    return y;
  }
};
