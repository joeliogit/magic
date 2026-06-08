# Fase 4 — Firmware Final

## Objetivo

Firmware completo del ESP32-S3 que integra:
- Inferencia de gestos en tiempo real con TFLite Micro
- Emisor IR para control de TV, A/C y audio
- WiFi + MQTT para dispositivos inteligentes y Alexa
- Bridge ESP-NOW con Raspberry Pi (si el modelo es grande)

---

## Archivos del Proyecto

| Archivo | Función |
|---|---|
| `magic_wand_final.ino` | Programa principal |
| `imu_filters.h` | Filtros IMU (Kalman, Paso Alto, etc.) |
| `gesture_model.h` | Modelo TFLite embebido como array C |
| `ir_commands.h` | Códigos IR de cada dispositivo |
| `wifi_control.h` | Control WiFi, MQTT, HTTP REST, Alexa |
| `espnow_bridge.h` | Bridge ESP-NOW con Raspberry Pi |
| `config_final.h` | Parámetros configurables |

---

## Configuración Previa

### 1. Generar gesture_model.h

Después de entrenar en Google Colab:
```bash
# Descargar model_quantized.tflite de Colab
# Convertir a array C:
xxd -i model_quantized.tflite > gesture_model.h

# Editar gesture_model.h:
# Cambiar: unsigned char model_quantized_tflite[]
# Por:     const unsigned char gesture_model_tflite[] PROGMEM
```

### 2. Configurar parámetros en config_final.h
```cpp
// WiFi
#define WIFI_SSID    "TuRedWiFi"
#define WIFI_PASS    "TuContraseña"

// MQTT (IP de tu Home Assistant)
#define MQTT_BROKER  "192.168.1.100"

// Habilitar/deshabilitar módulos
#define ENABLE_WIFI    1  // 1 = activo, 0 = desactivo
#define ENABLE_ESPNOW  0  // Mutuamente excluyente con WiFi en algunos casos
```

### 3. Capturar códigos IR de tus aparatos

Usar el receptor IR y el sketch `IRrecvDump`:
1. Cargar `IRrecvDump` en el ESP32
2. Apuntar tu control al receptor (GPIO 35)
3. Presionar cada botón que quieras programar
4. Copiar los códigos al `ir_commands.h`

---

## Librerías Necesarias (Arduino IDE)

Instalar desde Administrador de Librerías:

| Librería | Versión | Fuente |
|---|---|---|
| Adafruit MPU6050 | ≥2.2.0 | Arduino Library Manager |
| Adafruit Unified Sensor | ≥1.1.0 | Arduino Library Manager |
| IRremoteESP8266 | ≥2.8.0 | Arduino Library Manager |
| PubSubClient | ≥2.8.0 | Arduino Library Manager |
| TensorFlowLite_ESP32 | ≥0.9.0 | Repositorio GitHub |

### TensorFlow Lite Micro para ESP32
```
# Opción 1: Librería de Arduino IDE
Buscar "TensorFlowLite_ESP32" en Library Manager

# Opción 2: PlatformIO
lib_deps = 
  tanakamasayuki/TensorFlowLite_ESP32@^0.9.0
```

---

## Flujo del Firmware

```
setup():
  1. Inicializar UART (115200)
  2. Configurar pines (botón, LED, IR)
  3. Iniciar I2C + MPU6050
  4. Configurar filtros IMU
  5. Cargar modelo TFLite Micro
  6. Conectar WiFi + MQTT (si ENABLE_WIFI=1)
  7. Inicializar ESP-NOW (si ENABLE_ESPNOW=1)
  8. LED parpadea 3 veces → "Listo"

loop() @ 100Hz:
  1. Leer botón
  2. Si botón presionado → iniciar captura (LED ON)
  3. Si capturando → leer MPU6050 → aplicar filtros → guardar en buffer
  4. Si botón soltado → stopAndInfer():
     a. Resample buffer a (100, 9)
     b. Llenar tensor TFLite
     c. Ejecutar inferencia
     d. Si confianza ≥ 85% → executeGestureAction(gesture_id)
  5. MQTT keepalive
```

---

## Mapa de Gestos → Acciones (configurar según tus necesidades)

```cpp
// En magic_wand_final.ino, función executeGestureAction():
case GESTURE_CIRCLE:      // ⭕ Círculo
  ir_sender.sendNEC(IR_TV_POWER, 32);   // Editar con tu código IR
  break;

case GESTURE_ZAP:         // ⚡ Lanza
  ir_sender.sendRaw(AC_POWER_ON_RAW, AC_RAW_LEN, 38);  // Editar con tu A/C
  break;

case GESTURE_ZIGZAG:      // ⚡ Zigzag
  toggleSmartLight("living_room_light");  // Editar con tu entity_id de HA
  break;
```

---

## Tamaño de Memoria

| Recurso | Disponible | Usado (estimado) |
|---|---|---|
| Flash ESP32-S3 | 8MB | ~500KB (código + modelo) |
| RAM (DRAM) | 512KB | ~200KB (TFLite arena: 60KB) |
| PSRAM (si disponible) | 8MB | Puede alojar tensor arena grande |

---

## Depuración

```bash
# Monitor serial a 115200
# Ver salida de debug:

🪄 Magic Wand — Boot
Cargando modelo TFLite... OK [input: 1x100x9, output: 8 clases]
✅ WiFi conectado: 192.168.1.105
✅ MQTT conectado
✅ Magic Wand lista

⏺ Capturando gesto...
✅ Gesto capturado: 87 muestras (870.0 ms)
🧠 Inferencia... Probabilidades: [0.02, 0.05, 0.88, 0.01, 0.02, 0.01, 0.00, 0.01]
✨ Gesto: 2 (88.0% confianza)
🎯 Ejecutando acción para gesto 2
❄️  A/C: Encender
```

---

## OTA (Over-the-Air Updates)

Para actualizar el firmware sin cable:
```cpp
// Agregar en setup():
#include <ArduinoOTA.h>
ArduinoOTA.setHostname("magic-wand");
ArduinoOTA.begin();

// Agregar en loop():
ArduinoOTA.handle();
```

---

## Próximos Pasos y Mejoras Futuras

- [ ] Añadir modo de aprendizaje (agregar gesto en campo)
- [ ] LED RGB para feedback visual de gesto reconocido
- [ ] Sensor de batería (lectura de voltaje LiPo)
- [ ] Deep sleep entre gestos para ahorro de energía
- [ ] App móvil para configurar mapeo gesto→acción
- [ ] Soporte para múltiples habitaciones (diferentes sets de IR)
- [ ] Feedback háptico (motor de vibración)
