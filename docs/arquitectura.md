# Arquitectura del Sistema Magic Wand

## Diagrama General

```
┌─────────────────────────────────────────────────────────────────────┐
│                         MAGIC WAND                                   │
│                     (Varita mágica física)                           │
│                                                                      │
│   ┌──────────┐     ┌──────────────────┐     ┌─────────────────┐    │
│   │ MPU6050  │────▶│    ESP32-S3       │────▶│  LED Indicador  │    │
│   │ 6-DOF    │ I2C │  ┌────────────┐  │     └─────────────────┘    │
│   │ IMU      │     │  │ Filtros    │  │                             │
│   └──────────┘     │  │ Kalman     │  │     ┌─────────────────┐    │
│                    │  │ HighPass   │  │────▶│   LED IR        │    │
│   ┌──────────┐     │  │ Complem.   │  │     │   Emisor 940nm  │    │
│   │  Botón   │────▶│  └────────────┘  │     └─────────────────┘    │
│   │  Captura │     │  ┌────────────┐  │                             │
│   └──────────┘     │  │ TFLite     │  │     ┌─────────────────┐    │
│                    │  │ Micro      │  │────▶│   WiFi Antenna  │    │
│   ┌──────────┐     │  │ (gestos)   │  │     └─────────────────┘    │
│   │ LiPo     │────▶│  └────────────┘  │                             │
│   │ 3.7V     │     └──────────────────┘                             │
│   └──────────┘                                                       │
└─────────────────────────────────────────────────────────────────────┘
                              │
           ┌──────────────────┼──────────────────┐
           │                  │                  │
           ▼                  ▼                  ▼
   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
   │ IR Infrarrojo│  │  WiFi/MQTT   │  │   ESP-NOW    │
   │              │  │              │  │              │
   │ • TV         │  │ • HA MQTT    │  │ • Raspberry  │
   │ • A/C        │  │ • Focos      │  │   Pi Hub     │
   │ • Audio      │  │ • Enchufes   │  │              │
   │ • Proyector  │  │ • Alexa      │  │              │
   └──────────────┘  └──────────────┘  └──────────────┘
```

## Flujo de Datos (Tiempo Real — Producción)

```
[Usuario hace gesto]
        │
        ▼
[Botón presionado → captura inicia]
        │
        ▼ 100Hz (10ms)
[MPU6050: ax, ay, az, gx, gy, gz]
        │
        ▼
[Filtros digitales:]
  • Paso Alto   → eliminar DC/gravedad
  • Kalman      → estimar roll/pitch limpio
  • Complem.    → fusión gyro+accel
        │
        ▼
[Buffer: 9 features × N muestras]
        │
        ▼
[Botón soltado → inferencia]
        │
        ▼
[Resample → (100, 9) tensor]
        │
        ▼
┌───────────────────────────────┐
│  TFLite Micro (ESP32-S3)      │  ← Si modelo < 120KB
│  o                            │
│  ESP-NOW → Raspberry Pi       │  ← Si modelo > 120KB
│            TFLite Inference   │
└───────────────────────────────┘
        │
        ▼
[Clase + Confianza]
        │
   confidence >= 0.85?
        │
    ┌───┴───┐
   NO       SI
    │        │
  Ignorar  [Ejecutar acción del gesto]
             │
      ┌──────┼──────────┐
      │      │          │
      ▼      ▼          ▼
   [IR]  [WiFi/MQTT] [ESP-NOW]
```

## Flujo de Entrenamiento (Desarrollo)

```
[FASE 1] Firmware ESP32-S3
    Botón → Captura → Filtros → Serial CSV
                │
                ▼
[Script Python] serial_capture.py
    Lee serial → Guarda CSV en raw_data/<gesto>/
                │
                ▼
[FASE 2] build_dataset.py
    Lee CSVs → Ventaneo → Normalización → Aumentación → dataset.npz
                │
                ▼
[FASE 3] Google Colab
    dataset.npz → CNN-1D + LSTM → Entrenamiento → Evaluación
    → model_quantized.tflite → gesture_model.h (array C)
                │
                ▼
[FASE 4] Firmware Final
    gesture_model.h → TFLite Micro → Inferencia en tiempo real
    + IR + WiFi + ESP-NOW
```

## Módulos del Sistema

### ESP32-S3 (Microcontrolador Principal)

| Módulo | Función |
|---|---|
| `imu_filters.h` | Filtros Kalman, Paso Alto, Complementario |
| `gesture_model.h` | Modelo TFLite como array C |
| `ir_commands.h` | Tabla de comandos IR por dispositivo |
| `wifi_control.h` | WiFi, MQTT, HTTP REST para HA/Alexa |
| `espnow_bridge.h` | Protocolo ESP-NOW para Raspberry Pi |
| `config_final.h` | Parámetros del sistema |

### Raspberry Pi (Hub Opcional)

| Módulo | Función |
|---|---|
| `inference_server.py` | Servidor UDP + TFLite inference |
| `home_control.py` | Control MQTT y Home Assistant |
| `bridge_server.py` | Bridge general ESP-NOW ↔ WiFi |

## Decisión: ESP32 Standalone vs Raspberry Pi Hub

```
Criterios para ESP32 Standalone:
  ✅ Modelo TFLite INT8 < 120KB
  ✅ Precisión > 90%
  ✅ No se requiere baja latencia extrema
  ✅ Se prefiere portabilidad total

Criterios para usar Raspberry Pi como Hub:
  ✅ Modelo > 120KB (no cabe en flash ESP32)
  ✅ Se necesitan actualizaciones OTA del modelo sin reflash
  ✅ Se quiere logging/monitoring de gestos
  ✅ Integración compleja con múltiples APIs
```

## Tiempos de Latencia Objetivo

| Etapa | Tiempo Objetivo |
|---|---|
| Muestreo IMU (100Hz) | 10ms |
| Detección fin de gesto | <50ms |
| Inferencia TFLite (ESP32) | <30ms |
| Inferencia TFLite (Raspberry) | <20ms |
| Transmisión ESP-NOW | <5ms |
| Control IR | <10ms |
| Control WiFi/MQTT | <200ms |
| **Total botón→acción** | **< 300ms** |
