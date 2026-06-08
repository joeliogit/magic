// ============================================================
// Magic Wand — Fase 4: Firmware Final Completo
// ESP32-S3 con:
//   - TensorFlow Lite Micro (inferencia de gestos)
//   - Emisor IR (control de TV, A/C, etc.)
//   - WiFi + MQTT (Alexa, focos inteligentes)
//   - ESP-NOW (bridge con Raspberry Pi)
// ============================================================

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <IRremoteESP8266.h>
#include <IRsend.h>
#include <esp_now.h>
#include "imu_filters.h"
#include "gesture_model.h"      // Modelo TFLite como array C
#include "ir_commands.h"        // Comandos IR de cada dispositivo
#include "wifi_control.h"       // Control WiFi / MQTT / Alexa
#include "espnow_bridge.h"      // Bridge ESP-NOW con Raspberry Pi
#include "config_final.h"

// TFLite Micro
#include "tensorflow/lite/micro/all_ops_resolver.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/schema/schema_generated.h"

// ────────────────────────────────────────────────────────────
// TensorFlow Lite Micro — Setup
// ────────────────────────────────────────────────────────────
namespace {
  const tflite::Model*         tf_model     = nullptr;
  tflite::MicroInterpreter*    tf_interp    = nullptr;
  TfLiteTensor*                tf_input     = nullptr;
  TfLiteTensor*                tf_output    = nullptr;

  // Arena de memoria para TFLite (ajustar según modelo)
  constexpr int kTensorArenaSize = 60 * 1024;  // 60 KB
  uint8_t tensor_arena[kTensorArenaSize];
}

// ────────────────────────────────────────────────────────────
// Objetos globales
// ────────────────────────────────────────────────────────────
Adafruit_MPU6050 mpu;
IRsend           ir_sender(IR_TX_PIN);

KalmanFilter    kalman_roll, kalman_pitch;
HighPassFilter  hp_ax, hp_ay, hp_az;
ComplementaryFilter cf_roll, cf_pitch;

// Buffer circular de muestras para el gesto
float sample_buffer[MAX_WINDOW][N_FEATURES];
int   sample_count = 0;
bool  gesture_active = false;
bool  btn_prev = HIGH;

uint32_t t_last = 0;
float    yaw_est = 0.0f;

// Umbral de confianza para aceptar una predicción
#define CONFIDENCE_THRESHOLD  0.85f

// ────────────────────────────────────────────────────────────
// Setup
// ────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n🪄 Magic Wand — Boot");

  // ── Pines ──
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  ir_sender.begin();

  // ── I2C + MPU6050 ──
  Wire.begin(SDA_PIN, SCL_PIN);
  if (!mpu.begin()) {
    Serial.println("ERROR: MPU6050 no encontrado");
    blinkError();
  }
  mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  // ── Inicializar filtros ──
  kalman_roll.init();
  kalman_pitch.init();
  hp_ax.init(HP_ALPHA);
  hp_ay.init(HP_ALPHA);
  hp_az.init(HP_ALPHA);
  cf_roll.init();
  cf_pitch.init();

  // ── TensorFlow Lite Micro ──
  setupTFLite();

  // ── WiFi ──
#if ENABLE_WIFI
  setupWiFi();
  setupMQTT();
#endif

  // ── ESP-NOW ──
#if ENABLE_ESPNOW
  setupESPNow();
#endif

  Serial.println("✅ Magic Wand lista");
  ledReady();

  t_last = millis();
}

// ────────────────────────────────────────────────────────────
// Loop Principal
// ────────────────────────────────────────────────────────────
void loop() {
  bool btn_now = digitalRead(BUTTON_PIN);

  // ── Control del botón ──
  if (btn_now == LOW && btn_prev == HIGH) {
    startGestureCapture();
  } else if (btn_now == HIGH && btn_prev == LOW) {
    stopAndInfer();
  }
  btn_prev = btn_now;

  // ── Muestreo a 100Hz ──
  if (gesture_active) {
    uint32_t now = millis();
    if (now - t_last >= SAMPLE_PERIOD_MS) {
      t_last = now;
      sampleIMU();
    }
  }

  // ── MQTT keepalive ──
#if ENABLE_WIFI
  mqttLoop();
#endif
}

// ────────────────────────────────────────────────────────────
// TFLite Setup
// ────────────────────────────────────────────────────────────
void setupTFLite() {
  Serial.print("Cargando modelo TFLite... ");
  
  tf_model = tflite::GetModel(gesture_model_tflite);
  if (tf_model->version() != TFLITE_SCHEMA_VERSION) {
    Serial.println("ERROR: versión del esquema incompatible");
    blinkError();
  }

  static tflite::AllOpsResolver resolver;
  static tflite::MicroInterpreter static_interpreter(
    tf_model, resolver, tensor_arena, kTensorArenaSize
  );
  tf_interp = &static_interpreter;

  if (tf_interp->AllocateTensors() != kTfLiteOk) {
    Serial.println("ERROR: AllocateTensors falló");
    blinkError();
  }

  tf_input  = tf_interp->input(0);
  tf_output = tf_interp->output(0);
  
  Serial.printf("OK [input: %dx%dx%d, output: %d clases]\n",
    tf_input->dims->data[0],
    tf_input->dims->data[1],
    tf_input->dims->data[2],
    tf_output->dims->data[1]
  );
}

// ────────────────────────────────────────────────────────────
// Gestión de Gestos
// ────────────────────────────────────────────────────────────
void startGestureCapture() {
  gesture_active = true;
  sample_count   = 0;
  yaw_est        = 0.0f;

  kalman_roll.reset();  kalman_pitch.reset();
  hp_ax.reset();  hp_ay.reset();  hp_az.reset();
  cf_roll.reset();  cf_pitch.reset();

  digitalWrite(LED_PIN, HIGH);
  Serial.println("⏺ Capturando gesto...");
}

void sampleIMU() {
  if (sample_count >= MAX_WINDOW) return;  // Buffer lleno

  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  float dt = SAMPLE_PERIOD_MS / 1000.0f;

  float ax = a.acceleration.x / 9.81f;
  float ay = a.acceleration.y / 9.81f;
  float az = a.acceleration.z / 9.81f;
  float gx = g.gyro.x * RAD_TO_DEG;
  float gy = g.gyro.y * RAD_TO_DEG;
  float gz = g.gyro.z * RAD_TO_DEG;

  float acc_roll  = atan2f(ay, az) * RAD_TO_DEG;
  float acc_pitch = atan2f(-ax, sqrtf(ay*ay + az*az)) * RAD_TO_DEG;

  float roll_k  = kalman_roll.update(acc_roll, gx, dt);
  float pitch_k = kalman_pitch.update(acc_pitch, gy, dt);
  yaw_est += gz * dt;

  float ax_f = hp_ax.update(ax);
  float ay_f = hp_ay.update(ay);
  float az_f = hp_az.update(az);

  // Guardar en buffer: [ax_f, ay_f, az_f, gx, gy, gz, roll, pitch, yaw]
  sample_buffer[sample_count][0] = ax_f;
  sample_buffer[sample_count][1] = ay_f;
  sample_buffer[sample_count][2] = az_f;
  sample_buffer[sample_count][3] = gx;
  sample_buffer[sample_count][4] = gy;
  sample_buffer[sample_count][5] = gz;
  sample_buffer[sample_count][6] = roll_k;
  sample_buffer[sample_count][7] = pitch_k;
  sample_buffer[sample_count][8] = yaw_est;
  sample_count++;
}

void stopAndInfer() {
  gesture_active = false;
  digitalWrite(LED_PIN, LOW);

  Serial.printf("✅ Gesto capturado: %d muestras (%.1f ms)\n",
    sample_count, sample_count * 10.0f);

  if (sample_count < 10) {
    Serial.println("⚠️  Demasiado corto, ignorado");
    return;
  }

  // Interpolar/normalizar a MAX_WINDOW si es necesario
  float normalized[MAX_WINDOW][N_FEATURES];
  resampleGesture(sample_buffer, sample_count, normalized, MAX_WINDOW);

  // ── Inferencia ──
  int gesture_id = runInference(normalized);
  
  if (gesture_id >= 0) {
    executeGestureAction(gesture_id);
  }
}

// ────────────────────────────────────────────────────────────
// Inferencia TFLite
// ────────────────────────────────────────────────────────────
int runInference(float data[MAX_WINDOW][N_FEATURES]) {
  Serial.print("🧠 Inferencia... ");

  // Llenar tensor de entrada
  for (int t = 0; t < MAX_WINDOW; t++) {
    for (int f = 0; f < N_FEATURES; f++) {
      tf_input->data.f[t * N_FEATURES + f] = data[t][f];
    }
  }

  // Ejecutar modelo
  if (tf_interp->Invoke() != kTfLiteOk) {
    Serial.println("ERROR en inferencia");
    return -1;
  }

  // Leer probabilidades de salida
  float max_prob = 0.0f;
  int   max_idx  = -1;
  int   n_classes = tf_output->dims->data[1];

  Serial.print("Probabilidades: [");
  for (int i = 0; i < n_classes; i++) {
    float p = tf_output->data.f[i];
    Serial.printf("%.2f", p);
    if (i < n_classes - 1) Serial.print(", ");
    if (p > max_prob) {
      max_prob = p;
      max_idx  = i;
    }
  }
  Serial.println("]");

  if (max_prob < CONFIDENCE_THRESHOLD) {
    Serial.printf("⚠️  Confianza baja: %.1f%% — gesto no reconocido\n", max_prob * 100);
    return -1;
  }

  Serial.printf("✨ Gesto: %d (%.1f%% confianza)\n", max_idx, max_prob * 100);
  return max_idx;
}

// ────────────────────────────────────────────────────────────
// Ejecutar Acción según Gesto
// ────────────────────────────────────────────────────────────
void executeGestureAction(int gesture_id) {
  Serial.printf("🎯 Ejecutando acción para gesto %d\n", gesture_id);

  switch (gesture_id) {
    case GESTURE_CIRCLE:      // ⭕ Círculo → Toggle TV
      ir_sender.sendNEC(IR_TV_POWER, 32);
      Serial.println("📺 TV: Power Toggle");
      break;

    case GESTURE_SQUARE:      // ⬛ Cuadrado → Volumen +
      ir_sender.sendNEC(IR_TV_VOL_UP, 32);
      Serial.println("🔊 TV: Volumen +");
      break;

    case GESTURE_ZAP:         // ⚡ Lanza → A/C ON
      ir_sender.sendRaw(AC_POWER_ON_RAW, AC_RAW_LEN, 38);
      Serial.println("❄️  A/C: Encender");
      break;

    case GESTURE_LEFT_RIGHT:  // ➡️ Izq→Der → Canal siguiente
      ir_sender.sendNEC(IR_TV_CH_UP, 32);
      Serial.println("📺 TV: Canal +");
      break;

    case GESTURE_UP_DOWN:     // ⬇️ Arr→Ab → Canal anterior
      ir_sender.sendNEC(IR_TV_CH_DOWN, 32);
      Serial.println("📺 TV: Canal -");
      break;

    case GESTURE_ZIGZAG:      // ⚡ Zigzag → Foco WiFi toggle
#if ENABLE_WIFI
      toggleSmartLight("living_room_light");
#endif
      Serial.println("💡 Foco: Toggle");
      break;

    case GESTURE_SPIRAL:      // 🌀 Espiral → Escena Alexa "Noche"
#if ENABLE_WIFI
      activateAlexaScene("Buenas noches");
#endif
      Serial.println("🌙 Alexa: Escena Buenas noches");
      break;

    default:
      Serial.printf("❓ Gesto %d sin acción asignada\n", gesture_id);
      break;
  }

  // Feedback visual
  ledPulse(2);
}

// ────────────────────────────────────────────────────────────
// Utilidades
// ────────────────────────────────────────────────────────────
void resampleGesture(float src[][N_FEATURES], int src_len,
                     float dst[][N_FEATURES], int dst_len) {
  for (int t = 0; t < dst_len; t++) {
    float pos = (float)t * (src_len - 1) / (dst_len - 1);
    int   idx_lo = (int)pos;
    int   idx_hi = min(idx_lo + 1, src_len - 1);
    float frac   = pos - idx_lo;

    for (int f = 0; f < N_FEATURES; f++) {
      dst[t][f] = src[idx_lo][f] * (1.0f - frac) + src[idx_hi][f] * frac;
    }
  }
}

void blinkError() {
  while (1) {
    digitalWrite(LED_PIN, HIGH); delay(200);
    digitalWrite(LED_PIN, LOW);  delay(200);
  }
}

void ledReady() {
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_PIN, HIGH); delay(100);
    digitalWrite(LED_PIN, LOW);  delay(100);
  }
}

void ledPulse(int times) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_PIN, HIGH); delay(150);
    digitalWrite(LED_PIN, LOW);  delay(150);
  }
}
