// ============================================================
// Magic Wand — Fase 1: Firmware de Adquisición de Datos
// ESP32-C6 + MPU6050
// Filtros: Kalman, Paso Alto, Complementario
// Frecuencia: 100 Hz
//
// Botón: PRESIONAR = iniciar captura
//        SOLTAR    = detener captura y enviar #END_GESTURE
// ============================================================

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include "imu_filters.h"
#include "config.h"

// ────────────────────────────────────────────────────────────
// Objetos globales
// ────────────────────────────────────────────────────────────
Adafruit_MPU6050 mpu;

// Instancias de filtros
KalmanFilter kalman_roll;
KalmanFilter kalman_pitch;
HighPassFilter hp_ax, hp_ay, hp_az;
ComplementaryFilter cf_roll, cf_pitch;

// ────────────────────────────────────────────────────────────
// Variables de estado
// ────────────────────────────────────────────────────────────
bool capturing      = false;
uint32_t t_start    = 0;
uint32_t t_last     = 0;
uint32_t sample_count = 0;   // Contador de muestras en gesto actual

float roll_est  = 0.0f;
float pitch_est = 0.0f;
float yaw_est   = 0.0f;

// ── Debounce del botón ──
bool     btn_stable      = HIGH;   // Estado estable actual del botón
bool     btn_last_read   = HIGH;   // Última lectura raw del botón
uint32_t btn_debounce_ts = 0;      // Timestamp del último cambio detectado

#define DEBOUNCE_MS 50             // 50ms de debounce

// ────────────────────────────────────────────────────────────
// Setup
// ────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(200);

  // Botón e indicador LED
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // Inicializar I2C
  Wire.begin(SDA_PIN, SCL_PIN);

  // Inicializar MPU6050
  if (!mpu.begin()) {
    Serial.println("# ERROR: MPU6050 no encontrado. Revisa la conexion I2C.");
    while (1) {
      digitalWrite(LED_PIN, HIGH);
      delay(200);
      digitalWrite(LED_PIN, LOW);
      delay(200);
    }
  }

  // Configurar rango del sensor
  mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);  // Filtro DLPF hardware
  delay(100);

  // Inicializar filtros software
  kalman_roll.init(KALMAN_Q_ANGLE, KALMAN_Q_BIAS, KALMAN_R_MEASURE);
  kalman_pitch.init(KALMAN_Q_ANGLE, KALMAN_Q_BIAS, KALMAN_R_MEASURE);
  hp_ax.init(HP_ALPHA);
  hp_ay.init(HP_ALPHA);
  hp_az.init(HP_ALPHA);
  cf_roll.init(CF_ALPHA);
  cf_pitch.init(CF_ALPHA);

  // Calibrar offsets (mantener varita quieta 2 segundos)
  calibrateMPU();

  Serial.println("# Magic Wand Data Capture Ready");
  Serial.println("# ESP32-C6 + MPU6050 @ 100Hz");
  Serial.println("# Presiona y MANTEN el boton para capturar");
  Serial.println("# Suelta el boton para detener y guardar");
  Serial.println("# timestamp_ms,ax,ay,az,gx,gy,gz,roll,pitch,yaw,ax_f,ay_f,az_f");
  Serial.println("#READY");

  t_last = millis();
}

// ────────────────────────────────────────────────────────────
// Loop principal
// ────────────────────────────────────────────────────────────
void loop() {
  // ── Leer botón con debounce ──
  bool btn_read = digitalRead(BUTTON_PIN);
  uint32_t now  = millis();

  // Si la lectura cambió respecto a la última, reiniciar timer de debounce
  if (btn_read != btn_last_read) {
    btn_debounce_ts = now;
    btn_last_read   = btn_read;
  }

  // Si ha pasado suficiente tiempo desde el último cambio, aceptar como estable
  if ((now - btn_debounce_ts) >= DEBOUNCE_MS) {
    if (btn_read != btn_stable) {
      bool btn_prev = btn_stable;
      btn_stable    = btn_read;

      // ── Detectar flancos ──
      if (btn_stable == LOW && btn_prev == HIGH) {
        // Botón PRESIONADO → iniciar captura
        startCapture();
      }
      else if (btn_stable == HIGH && btn_prev == LOW) {
        // Botón SOLTADO → detener captura
        stopCapture();
      }
    }
  }

  // ── Captura a 100 Hz mientras el botón esté presionado ──
  if (capturing) {
    if (now - t_last >= SAMPLE_PERIOD_MS) {
      t_last = now;
      sample_count++;

      // Protección: máximo de muestras por gesto
      if (sample_count > MAX_SAMPLES) {
        Serial.println("# MAX_SAMPLES alcanzado, deteniendo captura");
        stopCapture();
        return;
      }

      sampleAndSend(now - t_start);
    }
  }
}

// ────────────────────────────────────────────────────────────
// Funciones
// ────────────────────────────────────────────────────────────

void startCapture() {
  if (capturing) return;  // Evitar doble inicio

  capturing    = true;
  t_start      = millis();
  t_last       = t_start;
  sample_count = 0;

  // Resetear filtros
  kalman_roll.reset();
  kalman_pitch.reset();
  hp_ax.reset();
  hp_ay.reset();
  hp_az.reset();
  cf_roll.reset();
  cf_pitch.reset();
  yaw_est = 0.0f;

  digitalWrite(LED_PIN, HIGH);
  Serial.println("#START_GESTURE");
}

void stopCapture() {
  if (!capturing) return;  // Evitar doble parada

  capturing = false;
  digitalWrite(LED_PIN, LOW);
  Serial.println("#END_GESTURE");

  // Informar cuántas muestras se capturaron
  Serial.print("# Muestras capturadas: ");
  Serial.println(sample_count);
}

void sampleAndSend(uint32_t ts_ms) {
  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  float dt = SAMPLE_PERIOD_MS / 1000.0f;

  // ── Aceleración cruda (g) ──
  float ax = a.acceleration.x / 9.81f;
  float ay = a.acceleration.y / 9.81f;
  float az = a.acceleration.z / 9.81f;

  // ── Giroscopio crudo (°/s) ──
  float gx = g.gyro.x * RAD_TO_DEG;
  float gy = g.gyro.y * RAD_TO_DEG;
  float gz = g.gyro.z * RAD_TO_DEG;

  // ── Ángulo desde acelerómetro (para fusión) ──
  float acc_roll  = atan2f(ay, az) * RAD_TO_DEG;
  float acc_pitch = atan2f(-ax, sqrtf(ay*ay + az*az)) * RAD_TO_DEG;

  // ── Filtro Complementario ──
  float roll_cf  = cf_roll.update(acc_roll, gx, dt);
  float pitch_cf = cf_pitch.update(acc_pitch, gy, dt);

  // ── Filtro de Kalman ──
  float roll_k  = kalman_roll.update(acc_roll, gx, dt);
  float pitch_k = kalman_pitch.update(acc_pitch, gy, dt);

  // ── Yaw por integración (sin magnetómetro solo es referencial) ──
  yaw_est += gz * dt;

  // ── Filtro Paso Alto (eliminar gravedad/DC) ──
  float ax_f = hp_ax.update(ax);
  float ay_f = hp_ay.update(ay);
  float az_f = hp_az.update(az);

  // ── Enviar por Serial ──
  // Usar roll_k / pitch_k (Kalman) como orientación estimada
  Serial.printf("%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
    ts_ms,
    ax, ay, az,
    gx, gy, gz,
    roll_k, pitch_k, yaw_est,
    ax_f, ay_f, az_f
  );
}

void calibrateMPU() {
  Serial.println("# Calibrando... mantener varita quieta 2 segundos");
  digitalWrite(LED_PIN, HIGH);
  delay(500);
  digitalWrite(LED_PIN, LOW);
  delay(500);
  digitalWrite(LED_PIN, HIGH);
  delay(500);
  digitalWrite(LED_PIN, LOW);
  delay(500);

  // Leer y descartar las primeras muestras para estabilizar filtros
  for (int i = 0; i < 100; i++) {
    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);
    delay(10);
  }

  Serial.println("# Calibracion completa");
}
