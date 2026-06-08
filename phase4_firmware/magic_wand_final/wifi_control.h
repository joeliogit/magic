// ============================================================
// Magic Wand — Control WiFi, MQTT y Alexa
// Incluye: focos inteligentes, enchufes, escenas de Alexa
// Compatible con: Home Assistant, ESP Home, node-red, fauxmo
// ============================================================
#pragma once
#include <WiFi.h>
#include <PubSubClient.h>
#include <HTTPClient.h>
#include "config_final.h"

// ── Clientes globales ──
static WiFiClient   wifi_client;
static PubSubClient mqtt_client(wifi_client);

// ── Estado de conexión ──
static bool wifi_connected  = false;
static bool mqtt_connected  = false;

// ────────────────────────────────────────────────────────────
// WiFi
// ────────────────────────────────────────────────────────────
void setupWiFi() {
  Serial.printf("Conectando a WiFi '%s'... ", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    wifi_connected = true;
    Serial.printf("\n✅ WiFi conectado: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("\n⚠️  WiFi no disponible — modo offline");
  }
}

// ────────────────────────────────────────────────────────────
// MQTT (para Home Assistant, Node-RED, etc.)
// ────────────────────────────────────────────────────────────
void setupMQTT() {
  if (!wifi_connected) return;
  
  mqtt_client.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt_client.setCallback(mqttCallback);
  
  connectMQTT();
}

void connectMQTT() {
  int attempts = 0;
  while (!mqtt_client.connected() && attempts < 5) {
    Serial.print("Conectando MQTT... ");
    
    bool ok;
    if (strlen(MQTT_USER) > 0) {
      ok = mqtt_client.connect(MQTT_CLIENT_ID, MQTT_USER, MQTT_PASS);
    } else {
      ok = mqtt_client.connect(MQTT_CLIENT_ID);
    }
    
    if (ok) {
      mqtt_connected = true;
      Serial.println("✅ MQTT conectado");
      mqtt_client.subscribe(MQTT_TOPIC_CMD);
    } else {
      Serial.printf("❌ MQTT error %d\n", mqtt_client.state());
      delay(2000);
      attempts++;
    }
  }
}

void mqttLoop() {
  if (!wifi_connected) return;
  
  if (!mqtt_client.connected()) {
    mqtt_connected = false;
    connectMQTT();
  }
  mqtt_client.loop();
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  // Comandos recibidos via MQTT (para control externo)
  Serial.printf("MQTT recibido [%s]: ", topic);
  for (int i = 0; i < length; i++) Serial.print((char)payload[i]);
  Serial.println();
}

void publishGesture(const char* gesture_name) {
  if (!mqtt_connected) return;
  mqtt_client.publish(MQTT_TOPIC_GESTURE, gesture_name);
}

// ────────────────────────────────────────────────────────────
// Control de Focos Inteligentes
// Compatible con Home Assistant REST API o Tuya Local
// ────────────────────────────────────────────────────────────

// Control via MQTT (Home Assistant)
void toggleSmartLight(const char* light_entity_id) {
  if (!mqtt_connected) return;
  
  // Publicar en el tópico de Home Assistant
  char topic[128];
  snprintf(topic, sizeof(topic), "homeassistant/light/%s/set", light_entity_id);
  mqtt_client.publish(topic, "{\"state\":\"TOGGLE\"}");
  
  Serial.printf("💡 Foco toggle: %s\n", light_entity_id);
}

void setLightBrightness(const char* light_entity_id, int brightness) {
  if (!mqtt_connected) return;
  
  char topic[128], payload[64];
  snprintf(topic, sizeof(topic), "homeassistant/light/%s/set", light_entity_id);
  snprintf(payload, sizeof(payload), "{\"state\":\"ON\",\"brightness\":%d}", brightness);
  mqtt_client.publish(topic, payload);
}

// Control via HTTP REST (Home Assistant API local)
void toggleLightHTTP(const char* ha_host, const char* token, const char* entity_id) {
  if (!wifi_connected) return;
  
  HTTPClient http;
  char url[256];
  snprintf(url, sizeof(url), "http://%s:8123/api/services/light/toggle", ha_host);
  
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Authorization", token);  // "Bearer <token>"
  
  char body[128];
  snprintf(body, sizeof(body), "{\"entity_id\":\"%s\"}", entity_id);
  
  int code = http.POST(body);
  Serial.printf("HTTP toggle light: %d\n", code);
  http.end();
}

// ────────────────────────────────────────────────────────────
// Alexa — Activar Escenas via Home Assistant
// (Requiere integración Alexa en Home Assistant)
// ────────────────────────────────────────────────────────────
void activateAlexaScene(const char* scene_name) {
  if (!mqtt_connected) return;
  
  // Publicar escena en Home Assistant via MQTT
  char topic[128];
  snprintf(topic, sizeof(topic), "homeassistant/scene/%s/turn_on", scene_name);
  mqtt_client.publish(topic, "");
  
  Serial.printf("🌙 Escena activada: %s\n", scene_name);
}

// ────────────────────────────────────────────────────────────
// Control de Enchufes Inteligentes
// ────────────────────────────────────────────────────────────
void toggleSmartSwitch(const char* switch_entity_id) {
  if (!mqtt_connected) return;
  
  char topic[128];
  snprintf(topic, sizeof(topic), "homeassistant/switch/%s/set", switch_entity_id);
  mqtt_client.publish(topic, "TOGGLE");
  
  Serial.printf("🔌 Enchufe toggle: %s\n", switch_entity_id);
}

// ────────────────────────────────────────────────────────────
// Control A/C via WiFi (p.ej. Sensibo, Midea, o ESPHome)
// ────────────────────────────────────────────────────────────
void setACPower(bool on) {
  if (!mqtt_connected) return;
  
  const char* state = on ? "ON" : "OFF";
  mqtt_client.publish("homeassistant/climate/ac_sala/mode/set", on ? "cool" : "off");
  Serial.printf("❄️  A/C: %s\n", state);
}

void setACTemperature(float temp) {
  if (!mqtt_connected) return;
  
  char payload[16];
  snprintf(payload, sizeof(payload), "%.1f", temp);
  mqtt_client.publish("homeassistant/climate/ac_sala/temperature/set", payload);
  Serial.printf("🌡️  A/C Temp: %.1f°C\n", temp);
}
