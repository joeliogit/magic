// ============================================================
// Magic Wand — Configuración del sistema
// ============================================================
// Tarjeta: ESP32-C6
// ============================================================
#pragma once

// ── Pines ESP32-C6 ──
// BOOT button del ESP32-C6 está en GPIO9 (no en GPIO0 como el S3)
#define SDA_PIN       6      // I2C SDA — GPIO6 (ESP32-C6)
#define SCL_PIN       7      // I2C SCL — GPIO7 (ESP32-C6)
#define BUTTON_PIN    9      // BOOT button del ESP32-C6 = GPIO9
#define LED_PIN       8      // LED RGB integrado del ESP32-C6 = GPIO8
#define IR_TX_PIN     10     // Emisor infrarrojo (Fase 4)

// ── Muestreo ──
#define SAMPLE_RATE_HZ    100         // Frecuencia de muestreo
#define SAMPLE_PERIOD_MS  (1000 / SAMPLE_RATE_HZ)  // 10 ms

// ── Parámetros Filtro Kalman ──
#define KALMAN_Q_ANGLE    0.001f   // Ruido del proceso (ángulo)
#define KALMAN_Q_BIAS     0.003f   // Ruido del proceso (sesgo giroscopio)
#define KALMAN_R_MEASURE  0.03f    // Ruido de medición del acelerómetro

// ── Parámetros Filtro Paso Alto ──
// alpha = tau / (tau + dt)
// tau = 0.2s, dt = 0.01s  →  alpha = 0.2 / (0.2 + 0.01) = 0.952
#define HP_ALPHA          0.952f

// ── Parámetros Filtro Complementario ──
#define CF_ALPHA          0.98f    // Peso al giroscopio

// ── Parámetros Media Móvil ──
#define MA_WINDOW         4        // Ventana de suavizado

// ── Constantes ──
#define RAD_TO_DEG        57.29578f   // 180 / PI
#define DEG_TO_RAD        0.017453f   // PI / 180

// ── Límites de captura ──
#define MAX_SAMPLES       500         // Máximo de muestras por gesto (5 seg @ 100Hz)
