// ============================================================
// Magic Wand — Bridge ESP-NOW con Raspberry Pi
// El ESP32 envía datos del MPU6050 a la Raspberry Pi,
// y la Raspberry ejecuta la inferencia y devuelve el resultado.
// ============================================================
#pragma once
#include <esp_now.h>
#include <WiFi.h>
#include "config_final.h"

// ── MAC address de la Raspberry Pi (ESP-NOW adapter) ──
// Configurar según tu Raspberry Pi
static uint8_t peer_mac[] = ESPNOW_PEER_MAC;

// ── Estructura de datos para enviar (gesto crudo) ──
typedef struct __attribute__((packed)) {
  uint8_t  msg_type;      // 0 = datos IMU, 1 = solicitud inferencia
  uint16_t n_samples;     // número de muestras
  float    data[100][9];  // buffer comprimido (se puede reducir)
} ESPNowGestureData;

// ── Estructura de respuesta de la Raspberry ──
typedef struct __attribute__((packed)) {
  uint8_t  msg_type;      // 2 = resultado inferencia
  int8_t   gesture_id;    // -1 si no reconocido
  float    confidence;    // probabilidad 0-1
  char     gesture_name[16];
} ESPNowInferenceResult;

static volatile bool espnow_result_ready = false;
static ESPNowInferenceResult last_result;
static esp_now_peer_info_t peer_info;

// ── Callbacks ──
void onESPNowSend(const uint8_t *mac, esp_now_send_status_t status) {
  Serial.printf("ESP-NOW send: %s\n", 
    status == ESP_NOW_SEND_SUCCESS ? "✅ OK" : "❌ Error");
}

void onESPNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len == sizeof(ESPNowInferenceResult)) {
    memcpy(&last_result, data, sizeof(ESPNowInferenceResult));
    espnow_result_ready = true;
    Serial.printf("ESP-NOW recv: gesto=%d conf=%.2f nombre=%s\n",
      last_result.gesture_id, last_result.confidence, last_result.gesture_name);
  }
}

// ────────────────────────────────────────────────────────────
// Inicialización ESP-NOW
// ────────────────────────────────────────────────────────────
void setupESPNow() {
  // ESP-NOW requiere WiFi en modo STA
  WiFi.mode(WIFI_STA);
  
  if (esp_now_init() != ESP_OK) {
    Serial.println("❌ ESP-NOW init falló");
    return;
  }
  
  esp_now_register_send_cb(onESPNowSend);
  esp_now_register_recv_cb(onESPNowRecv);
  
  // Registrar peer (Raspberry Pi)
  memset(&peer_info, 0, sizeof(peer_info));
  memcpy(peer_info.peer_addr, peer_mac, 6);
  peer_info.channel = 0;
  peer_info.encrypt = false;
  
  if (esp_now_add_peer(&peer_info) != ESP_OK) {
    Serial.println("⚠️  No se pudo agregar peer ESP-NOW");
    return;
  }
  
  Serial.println("✅ ESP-NOW inicializado");
}

// ────────────────────────────────────────────────────────────
// Enviar gesto a Raspberry Pi para inferencia
// ────────────────────────────────────────────────────────────
int sendGestureForInference(float data[][9], int n_samples) {
  ESPNowGestureData pkt;
  pkt.msg_type = 1;  // solicitud de inferencia
  pkt.n_samples = min(n_samples, 100);
  
  for (int t = 0; t < pkt.n_samples; t++) {
    for (int f = 0; f < 9; f++) {
      pkt.data[t][f] = data[t][f];
    }
  }
  
  espnow_result_ready = false;
  esp_err_t result = esp_now_send(peer_mac, (uint8_t*)&pkt, sizeof(pkt));
  
  if (result != ESP_OK) {
    Serial.println("❌ Error enviando datos por ESP-NOW");
    return -1;
  }
  
  // Esperar resultado (timeout 500ms)
  uint32_t timeout = millis() + 500;
  while (!espnow_result_ready && millis() < timeout) {
    delay(10);
  }
  
  if (!espnow_result_ready) {
    Serial.println("⚠️  Timeout esperando respuesta de Raspberry Pi");
    return -1;
  }
  
  return last_result.gesture_id;
}
