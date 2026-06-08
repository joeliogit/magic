# Hardware — Esquemáticos y Conexiones

## Lista de Materiales Completa (BOM)

| # | Componente | Cantidad | Notas |
|---|---|---|---|
| 1 | ESP32-S3 (dev board) | 1 | Con mínimo 8MB Flash |
| 2 | MPU6050 (módulo GY-521) | 1 | I2C, 3.3V |
| 3 | LED IR 940nm (5mm) | 1 | Con encapsulado transparente |
| 4 | Transistor NPN 2N2222 | 1 | Para amplificar corriente del IR |
| 5 | Resistencia 33Ω (1/4W) | 1 | En serie con LED IR |
| 6 | Resistencia 1KΩ (1/4W) | 1 | Base del transistor |
| 7 | Receptor IR TSOP38238 | 1 | Solo para capturar códigos IR |
| 8 | Botón táctil (6mm) | 1 | Para inicio/fin de gesto |
| 9 | Batería LiPo 3.7V 500mAh | 1 | Con conector JST-PH 2.0 |
| 10 | Módulo cargador TP4056 | 1 | Con protección sobre-descarga |
| 11 | Regulador 3.3V (AMS1117) | 1 | Si el ESP32 no tiene regulador |
| 12 | PCB / protoboard | 1 | Para prototipo inicial |
| 13 | Conector USB-C | 1 | Para carga de batería |

### Hardware Opcional (Raspberry Pi Hub)
| # | Componente | Cantidad | Notas |
|---|---|---|---|
| 14 | Raspberry Pi 4 (2GB) | 1 | Para inferencia del modelo grande |
| 15 | MicroSD 16GB | 1 | Para OS Raspberry Pi |
| 16 | Dongle WiFi USB | 1 | Para ESP-NOW bridge (modo monitor) |

---

## Diagrama de Conexiones

### MPU6050 → ESP32-S3

```
ESP32-S3         MPU6050 (GY-521)
──────────       ────────────────
3.3V         →  VCC
GND          →  GND
GPIO 8 (SDA) →  SDA
GPIO 9 (SCL) →  SCL
GPIO 4       →  INT (opcional)
             →  AD0: GND (dirección I2C: 0x68)
                     3.3V (dirección I2C: 0x69)
```

### Emisor IR → ESP32-S3

```
ESP32-S3          Circuito IR
──────────        ──────────────────────────────
GPIO 38      →   Resistencia 1KΩ → Base (2N2222)
GND          →   Emisor (2N2222)
5V ó 3.3V    →   Resistencia 33Ω → Ánodo LED IR
                  Cátodo LED IR → Colector (2N2222)

Esquema:
3.3V ──[33Ω]──[LED IR 940nm]──[Colector 2N2222]──GND
                                [Emisor  2N2222]──GND
GPIO38 ──[1KΩ]──────────────────[Base    2N2222]
```

> **Nota:** Con 3.3V y resistencia de 33Ω, la corriente por el LED será ~(3.3 - 1.2) / 33 ≈ 63mA en pulso. El transistor amplifica esto, aumentando el alcance del IR.

### Receptor IR (Solo para capturar códigos)

```
ESP32-S3          TSOP38238
──────────        ─────────
3.3V         →   VCC (pin 2)
GND          →   GND (pin 1)
GPIO 35      →   DATA (pin 3)
```

### Botón → ESP32-S3

```
ESP32-S3          Botón
──────────        ──────────
GPIO 0       →   Terminal A del botón
GND          →   Terminal B del botón

(Usar INPUT_PULLUP en firmware → LOW cuando presionado)
```

### Alimentación

```
                    USB-C
                      │
                   TP4056
                   Cargador
                      │ BAT+
                      │
                LiPo 3.7V
                (500mAh)
                      │
                  ┌───┘
                  │ (3.7V)
              AMS1117-3.3V
               Regulador
                  │ (3.3V)
              ESP32-S3 VIN
              MPU6050 VCC
```

---

## Consideraciones de Diseño Mecánico

### Forma de Varita
- Diámetro recomendado: 15-20mm (para alojar el ESP32-S3)
- Longitud recomendada: 25-35cm
- Material: PLA impreso en 3D, madera torneada, o tubo de PVC

### Posicionamiento del MPU6050
- Colocar en el **extremo de la punta** de la varita
- Orientación: eje Z alineado con el eje longitudinal de la varita
- Fijación rígida (sin vibración mecánica)

### LED IR
- Colocar en la **punta** de la varita, apuntando hacia adelante
- Ángulo de emisión: 20-30° para mayor alcance

### Batería y cargador
- Ubicar en el **mango** (extremo opuesto a la punta)
- Fácil acceso al puerto USB-C para recarga

---

## Verificación Rápida del Hardware

### 1. Verificar MPU6050
```cpp
// En setup():
Wire.begin(8, 9);
Serial.println(Wire.scan());  // Debe mostrar 0x68 o 0x69
```

### 2. Verificar emisor IR
```cpp
// Enviar señal de prueba y verificar con cámara de teléfono
// (Las cámaras pueden ver la luz IR)
ir_sender.sendNEC(0xFFFFFFFF, 32);
```

### 3. Verificar consumo de energía
| Estado | Consumo ESP32-S3 |
|---|---|
| Sleep profundo | ~20μA |
| Activo + WiFi | ~150-200mA |
| Activo sin WiFi | ~80-100mA |
| Pico IR emisión | +200mA momentáneo |

Con batería de 500mAh y uso WiFi intermitente: **~3-5 horas de operación**
