# 🪄 Magic Wand — Control Universal por Gestos

> **Control universal estilo varita mágica de Harry Potter basado en ESP32-S3 + MPU6050 con reconocimiento de gestos por Red Neuronal.**

---

## 📖 Descripción General

Magic Wand es un sistema embebido inteligente que reconoce movimientos en el aire (gestos) usando un acelerómetro/giroscopio MPU6050 montado en una varita, y activa dispositivos del hogar como televisores, aires acondicionados, contactos inteligentes y focos Alexa mediante protocolos IR, WiFi y ESP-NOW.

El reconocimiento de gestos se realiza mediante una Red Neuronal (LSTM/CNN-1D) entrenada para distinguir patrones de movimiento en series temporales de aceleración + orientación.

---

## 🗂️ Estructura del Proyecto

```
magic/
├── README.md                        ← Este archivo
├── docs/
│   ├── arquitectura.md              ← Diagrama de arquitectura general
│   ├── hardware.md                  ← Conexiones y esquemáticos
│   ├── gestures.md                  ← Diccionario de gestos reconocidos
│   └── protocols.md                 ← Protocolos IR, WiFi, ESP-NOW, Alexa
│
├── phase1_data_acquisition/         ← FASE 1: Adquisición de datos
│   ├── firmware/
│   │   └── magic_wand_capture/
│   │       ├── magic_wand_capture.ino
│   │       ├── imu_filters.h        ← Filtros (Kalman, paso alto, etc.)
│   │       └── config.h
│   ├── serial_reader/
│   │   └── serial_capture.py        ← Script Python para capturar datos del serial
│   └── README_phase1.md
│
├── phase2_dataset/                  ← FASE 2: Armado del Dataset
│   ├── raw_data/                    ← CSVs crudos por gesto
│   │   ├── circle/
│   │   ├── square/
│   │   ├── zap/                     ← "Lanza" (movimiento tipo Expelliarmus)
│   │   ├── left_right/
│   │   ├── up_down/
│   │   └── zigzag/
│   ├── processed/
│   │   └── dataset.npz              ← Dataset final normalizado
│   ├── visualize_gestures.py        ← Visualizador de muestras
│   ├── build_dataset.py             ← Script de construcción del dataset
│   └── README_phase2.md
│
├── phase3_training/                 ← FASE 3: Entrenamiento NN
│   ├── Magic_Wand_Training.ipynb    ← Notebook Google Colab
│   ├── models/
│   │   ├── model_full.h5            ← Modelo Keras completo
│   │   ├── model_quantized.tflite   ← Modelo TFLite cuantizado (para ESP32)
│   │   └── model_labels.json        ← Etiquetas de clases
│   └── README_phase3.md
│
├── phase4_firmware/                 ← FASE 4: Firmware Final
│   ├── magic_wand_final/
│   │   ├── magic_wand_final.ino
│   │   ├── gesture_model.h          ← Modelo TFLite embebido (array C)
│   │   ├── ir_commands.h            ← Comandos IR por dispositivo
│   │   ├── wifi_control.h           ← Control WiFi / Alexa
│   │   ├── espnow_bridge.h          ← Bridge ESP-NOW con Raspberry Pi
│   │   ├── imu_filters.h            ← Filtros reutilizados de fase 1
│   │   └── config.h
│   └── README_phase4.md
│
└── raspberry_bridge/                ← (Opcional) Raspberry Pi como hub
    ├── bridge_server.py             ← Servidor que recibe datos del ESP32
    ├── inference_server.py          ← Inferencia en Raspberry si el modelo es grande
    └── home_control.py              ← Control de dispositivos desde Raspberry
```

---

## 🚀 Fases del Proyecto

### [FASE 1] — Adquisición de Datos
**Objetivo:** Capturar señales del MPU6050 durante gestos con el ESP32-S3 y guardarlas como dataset crudo.

- Firmware ESP32-S3 con MPU6050 vía I2C
- Filtros: Kalman, paso alto, complementario
- Botón de inicio/fin de captura
- Envío de datos por Serial USB (115200 baud)
- Script Python para leer y guardar CSVs

👉 [Ver documentación Fase 1](phase1_data_acquisition/README_phase1.md)

---

### [FASE 2] — Construcción del Dataset
**Objetivo:** Organizar, limpiar, normalizar y etiquetar las muestras capturadas.

- Separación por tipo de gesto
- Ventaneo temporal (sliding window)
- Normalización min-max / z-score
- Generación de `dataset.npz` listo para entrenamiento

👉 [Ver documentación Fase 2](phase2_dataset/README_phase2.md)

---

### [FASE 3] — Entrenamiento de la Red Neuronal
**Objetivo:** Entrenar un modelo LSTM o CNN-1D en Google Colab para clasificar gestos.

- Arquitectura: CNN-1D + LSTM híbrida
- Cuantización post-entrenamiento → `.tflite`
- Conversión a array C para ESP32
- Evaluación: accuracy, matriz de confusión

👉 [Ver documentación Fase 3](phase3_training/README_phase3.md)

---

### [FASE 4] — Firmware Final
**Objetivo:** Firmware ESP32-S3 completo con inferencia en tiempo real y control de dispositivos.

- TensorFlow Lite Micro en ESP32-S3
- Emisor IR (NEC, RC5, Samsung, LG, etc.)
- Control WiFi (HTTP/MQTT para Alexa/Smart Home)
- Bridge ESP-NOW → Raspberry Pi (si el modelo no cabe en ESP32)

👉 [Ver documentación Fase 4](phase4_firmware/README_phase4.md)

---

## 🔧 Hardware Requerido

| Componente | Descripción |
|---|---|
| ESP32-S3 | Microcontrolador principal (con TensorFlow Lite Micro support) |
| MPU6050 | Acelerómetro + Giroscopio 6-DOF, I2C |
| Emisor IR | LED infrarrojo 940nm + transistor NPN (2N2222) |
| Botón táctil | Para iniciar/detener captura |
| LiPo 3.7V 500mAh | Batería recargable |
| Módulo TP4056 | Cargador LiPo |
| Raspberry Pi 4 | (Opcional) Hub de inferencia y control |

---

## 📡 Protocolos de Comunicación

| Protocolo | Uso |
|---|---|
| **IR (Infrarrojo)** | TV, A/C, equipos de audio |
| **WiFi HTTP/MQTT** | Focos inteligentes, enchufes WiFi, Alexa |
| **ESP-NOW** | Comunicación ultra-rápida ESP32 ↔ Raspberry / otros ESP32 |
| **Serial USB** | Solo en Fase 1 (recolección de datos) |

---

## 🧠 Gestos Reconocidos (Diccionario Inicial)

| Gesto | Código | Acción Ejemplo |
|---|---|---|
| ⭕ Círculo | `CIRCLE` | Encender/apagar TV |
| ⬛ Cuadrado | `SQUARE` | Subir/bajar volumen |
| ⚡ Lanza (Expelliarmus) | `ZAP` | Encender A/C |
| ➡️ Izquierda→Derecha | `LEFT_RIGHT` | Canal siguiente |
| ⬇️ Arriba→Abajo | `UP_DOWN` | Canal anterior |
| ⚡ Zigzag | `ZIGZAG` | Encender foco |
| 🌀 Espiral | `SPIRAL` | Activar escena Alexa |

---

## ⚡ Flujo de Datos (Producción)

```
[MPU6050] → [ESP32-S3]
                │
                ├──(Modelo cabe en ESP32)──→ [Inferencia Local]──→ [IR/WiFi/ESP-NOW]
                │                                                          │
                └──(Modelo grande)──→ [ESP-NOW]──→ [Raspberry Pi]──→ [Control]
                                                          │
                                                    [Inferencia]
                                                          │
                                               [WiFi/IR/Alexa API]
```

---

## 🛠️ Requisitos de Software

### Para la PC / Mac (Fase 1 y 2)
```bash
pip install pyserial numpy pandas matplotlib scikit-learn
```

### Para Google Colab (Fase 3)
- TensorFlow 2.x
- NumPy, Matplotlib, Scikit-learn
- xxd (para conversión a C array)

### Para ESP32-S3 (Arduino IDE o PlatformIO)
- **Plataforma:** `esp32` by Espressif (v2.x+)
- **Librerías:**
  - `Adafruit MPU6050`
  - `ElectraSchematic/IRremoteESP8266` (IRremoteESP8266)
  - `TensorFlowLite_ESP32`
  - `ESP-NOW` (incluida en esp32 core)
  - `AsyncMQTT` o `PubSubClient`

---

## 📋 Diagrama de Conexiones ESP32-S3

```
ESP32-S3          MPU6050
---------         --------
GPIO 8  (SDA) ──→ SDA
GPIO 9  (SCL) ──→ SCL
3.3V          ──→ VCC
GND           ──→ GND
GPIO 4 (INT)  ──→ INT  (opcional, para data ready)

ESP32-S3          LED IR
---------         -------
GPIO 38       ──→ Base transistor 2N2222
GND           ──→ Emisor transistor
              LED 940nm con resistencia 33Ω al colector

ESP32-S3          Botón
---------         ------
GPIO 0        ──→ Un lado del botón
GND           ──→ Otro lado (INPUT_PULLUP)
```

---

## 📄 Licencia

MIT License — Libre para uso personal y educativo.

---

## 🙋 Autor

Proyecto desarrollado como sistema de control domótico inteligente basado en gestos con IA embebida.

---

*"Lumos Maxima"* 🪄✨
