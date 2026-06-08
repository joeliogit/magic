// ============================================================
// Magic Wand — Config Final (Fase 4)
// ============================================================
#pragma once

// ── Pines ──
#define SDA_PIN       8
#define SCL_PIN       9
#define BUTTON_PIN    0
#define LED_PIN       2
#define IR_TX_PIN     38

// ── Muestreo ──
#define SAMPLE_PERIOD_MS  10    // 100 Hz
#define MAX_WINDOW        100   // 1 segundo @ 100Hz
#define N_FEATURES        9     // ax_f, ay_f, az_f, gx, gy, gz, roll, pitch, yaw

// ── Filtros ──
#define HP_ALPHA          0.952f
#define CF_ALPHA          0.98f

// ── Constantes ──
#define RAD_TO_DEG        57.29578f

// ── Protocolos habilitados ──
#define ENABLE_WIFI       1   // 0 para desactivar WiFi
#define ENABLE_ESPNOW     0   // 1 para activar bridge con Raspberry Pi
                              // (mutuamente excluyente con WiFi en algunos configs)

// ── WiFi ──
#define WIFI_SSID         "TuRedWiFi"
#define WIFI_PASS         "TuContrasena"

// ── MQTT (para Alexa via Home Assistant o similar) ──
#define MQTT_BROKER       "192.168.1.100"  // IP del broker MQTT
#define MQTT_PORT         1883
#define MQTT_USER         ""
#define MQTT_PASS         ""
#define MQTT_CLIENT_ID    "magic_wand"

// ── Tópicos MQTT ──
#define MQTT_TOPIC_GESTURE  "magic_wand/gesture"
#define MQTT_TOPIC_CMD      "magic_wand/command"

// ── IDs de Gestos (deben coincidir con el modelo entrenado) ──
#define GESTURE_CIRCLE      0
#define GESTURE_SQUARE      1
#define GESTURE_ZAP         2
#define GESTURE_LEFT_RIGHT  3
#define GESTURE_UP_DOWN     4
#define GESTURE_ZIGZAG      5
#define GESTURE_SPIRAL      6
#define GESTURE_IDLE        7

// ── ESP-NOW ──
// MAC address de la Raspberry Pi (configurar en bridge)
#define ESPNOW_PEER_MAC   {0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF}
