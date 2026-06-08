# Protocolos de Comunicación

## 1. IR (Infrarrojo)

### Descripción
Protocolo unidireccional de corto alcance (~5-10m). Usado para TV, A/C, equipos de audio y proyectores que no tienen conectividad WiFi.

### Protocolos soportados (IRremoteESP8266)
| Protocolo | Uso común |
|---|---|
| NEC | Samsung, LG, Hisense (TV) |
| RC5 / RC6 | Philips, Thomson |
| Sony (SIRC) | Sony TV y Audio |
| RAW | A/C (tramas complejas) |
| Panasonic | Panasonic TV y A/C |
| Sharp | Sharp TV |
| Mitsubishi | Mitsubishi A/C |
| Daikin | Daikin A/C |
| Fujitsu | Fujitsu A/C |

### Librería
```
IRremoteESP8266 by crankyoldgit
https://github.com/crankyoldgit/IRremoteESP8266
```

### Cómo capturar tus códigos IR
1. Conectar receptor TSOP38238 a GPIO 35
2. Cargar sketch `IRrecvDump` de la librería
3. Abrir Serial Monitor
4. Presionar cada botón del control original
5. Copiar valores al archivo `ir_commands.h`

### Alcance y ángulo
- Alcance: 5-10 metros (con 3.3V) / hasta 15m (con 5V)
- Ángulo de emisión: 20-30°
- Posicionar la varita apuntando hacia el aparato

---

## 2. WiFi — MQTT (para Home Assistant)

### Descripción
Control de dispositivos WiFi nativos (focos inteligentes, enchufes, A/C WiFi) a través de un broker MQTT, preferentemente **Home Assistant**.

### Flujo
```
ESP32-S3 → MQTT Broker → Home Assistant → Dispositivo
                              ↓
                      Alexa / Google Home
```

### Configuración Home Assistant
1. Instalar Home Assistant en Raspberry Pi o servidor
2. Instalar complemento "MQTT Broker" (Mosquitto)
3. Configurar integración "MQTT" en HA
4. Los dispositivos Tuya/Alexa se integran via sus propias integraciones

### Tópicos MQTT usados
| Tópico | Dirección | Descripción |
|---|---|---|
| `magic_wand/gesture` | ESP32 → HA | Nombre del gesto detectado |
| `magic_wand/command` | HA → ESP32 | Comandos externos |
| `homeassistant/light/<id>/set` | ESP32 → HA | Control de focos |
| `homeassistant/switch/<id>/set` | ESP32 → HA | Control de enchufes |
| `homeassistant/climate/<id>/mode/set` | ESP32 → HA | Modo del A/C |

### Formato de payload
```json
// Encender foco
{"state": "ON", "brightness": 255}

// Apagar foco
{"state": "OFF"}

// Activar escena
(publicar en homeassistant/scene/<scene_id>/turn_on)
```

---

## 3. WiFi — HTTP REST (Home Assistant API)

### Descripción
Alternativa a MQTT para control directo via API de Home Assistant. Más simple de configurar pero mayor latencia.

### Autenticación
Generar **Long-Lived Access Token** en:
```
Home Assistant → Tu perfil → Tokens de larga duración
```

### Endpoints usados
```http
POST http://<HA_IP>:8123/api/services/<dominio>/<servicio>
Authorization: Bearer <token>
Content-Type: application/json

{"entity_id": "light.sala"}
```

### Servicios comunes
| Dominio | Servicio | Función |
|---|---|---|
| `light` | `toggle` | Toggle foco |
| `light` | `turn_on` | Encender foco |
| `switch` | `toggle` | Toggle enchufe |
| `climate` | `set_hvac_mode` | Modo A/C |
| `scene` | `turn_on` | Activar escena |
| `automation` | `trigger` | Disparar automatización |

---

## 4. Alexa (via Home Assistant)

### Descripción
Alexa no tiene una API directa para dispositivos terceros fácilmente. La integración se hace a través de **Home Assistant Cloud** (Nabu Casa) o el **skill oficial de HA**.

### Opciones de integración
1. **Nabu Casa** ($6.50/mes): conecta HA con Alexa Cloud automáticamente
2. **HA Alexa Media Player**: para controlar el Echo desde HA
3. **fauxmo** (librería Python): simular dispositivos WeMo para Alexa

### Flujo con Nabu Casa
```
Magic Wand → MQTT → Home Assistant → Nabu Casa Cloud → Alexa
```

### Activar escenas desde ESP32
```cpp
// En wifi_control.h:
// Publica en el tópico de HA, que Alexa ya tiene configurada
mqtt_client.publish("homeassistant/scene/buenas_noches/turn_on", "");
```

---

## 5. ESP-NOW

### Descripción
Protocolo propietario de Espressif para comunicación P2P entre ESP32s (y con adaptadores WiFi en Raspberry Pi). Ultra baja latencia (<5ms), alcance ~100-200m en interiores.

### Cuándo usar ESP-NOW
- Cuando el modelo TFLite no cabe en el ESP32
- Cuando se quiere una Raspberry Pi como hub central
- Para escalar a múltiples varitas o controladores

### Configuración en Raspberry Pi
```bash
# Instalar dependencias
sudo apt-get install python3-pip
pip3 install espnow-gateway paho-mqtt

# Encontrar MAC address del adaptador WiFi
ip link show
```

### Estructura de paquetes
```c
// ESP32 → Raspberry: datos IMU
typedef struct {
  uint8_t  msg_type;     // 1 = solicitud inferencia
  uint16_t n_samples;
  float    data[100][9]; // buffer IMU
} ESPNowGestureData;

// Raspberry → ESP32: resultado
typedef struct {
  uint8_t  msg_type;    // 2 = resultado
  int8_t   gesture_id;
  float    confidence;
  char     gesture_name[16];
} ESPNowInferenceResult;
```

---

## Resumen de Latencias

| Protocolo | Latencia típica | Latencia máxima |
|---|---|---|
| IR | 10ms | 30ms |
| ESP-NOW | 2-5ms | 15ms |
| MQTT local | 20-50ms | 150ms |
| HTTP REST local | 50-100ms | 300ms |
| Alexa Cloud | 200-500ms | 2000ms |
