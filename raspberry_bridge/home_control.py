#!/usr/bin/env python3
"""
Magic Wand — Home Control desde Raspberry Pi
Control de dispositivos del hogar desde Python.
Actúa como hub central cuando el ESP32 usa ESP-NOW bridge.
"""

import json
import paho.mqtt.client as mqtt
import requests
import time

# ── Configuración ──
MQTT_BROKER  = "localhost"       # IP del broker MQTT (Home Assistant)
MQTT_PORT    = 1883
MQTT_USER    = ""
MQTT_PASS    = ""

HA_URL   = "http://homeassistant.local:8123"
HA_TOKEN = "YOUR_LONG_LIVED_TOKEN"  # Generar en Home Assistant

# ── Mapa de gestos a acciones ──
GESTURE_ACTIONS = {
    "circle":     {"type": "mqtt", "topic": "home/tv/power",     "payload": "toggle"},
    "square":     {"type": "mqtt", "topic": "home/tv/volume",    "payload": "up"},
    "zap":        {"type": "ha",   "service": "climate.turn_on", "entity": "climate.ac_sala"},
    "left_right": {"type": "mqtt", "topic": "home/tv/channel",   "payload": "up"},
    "up_down":    {"type": "mqtt", "topic": "home/tv/channel",   "payload": "down"},
    "zigzag":     {"type": "ha",   "service": "light.toggle",    "entity": "light.sala"},
    "spiral":     {"type": "ha",   "service": "scene.turn_on",   "entity": "scene.buenas_noches"},
}


class HomeController:
    def __init__(self):
        self.mqtt_client = mqtt.Client()
        if MQTT_USER:
            self.mqtt_client.username_pw_set(MQTT_USER, MQTT_PASS)
        self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT)
        self.mqtt_client.loop_start()
    
    def execute_gesture(self, gesture_name: str):
        action = GESTURE_ACTIONS.get(gesture_name)
        if not action:
            print(f"⚠️  Sin acción para gesto: {gesture_name}")
            return
        
        print(f"🎯 Ejecutando: {gesture_name} → {action}")
        
        if action["type"] == "mqtt":
            self.mqtt_client.publish(action["topic"], action["payload"])
        elif action["type"] == "ha":
            self._ha_call_service(action["service"], action["entity"])
    
    def _ha_call_service(self, service: str, entity_id: str):
        domain, svc = service.split(".")
        url = f"{HA_URL}/api/services/{domain}/{svc}"
        headers = {
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json"
        }
        data = {"entity_id": entity_id}
        
        try:
            r = requests.post(url, headers=headers, json=data, timeout=3)
            print(f"   HA {service}: {r.status_code}")
        except Exception as e:
            print(f"   ❌ Error HA: {e}")
    
    def stop(self):
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
