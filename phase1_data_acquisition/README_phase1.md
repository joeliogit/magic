# Fase 1 — Adquisición de Datos

## Objetivo

Capturar señales del **MPU6050** (acelerómetro + giroscopio) durante gestos realizados con la varita, aplicar filtros digitales para limpiar la señal, y transmitir los datos por Serial USB a la PC para construir el dataset.

---

## Hardware

| Componente | Conexión ESP32-S3 |
|---|---|
| MPU6050 SDA | GPIO 8 |
| MPU6050 SCL | GPIO 9 |
| MPU6050 VCC | 3.3V |
| MPU6050 GND | GND |
| Botón captura | GPIO 0 (INPUT_PULLUP) |
| LED indicador | GPIO 2 |

---

## Filtros Implementados

### 1. Filtro Pasa-Alto (High-Pass Filter)
Elimina la componente DC de la gravedad en el acelerómetro.
```
y[n] = α * (y[n-1] + x[n] - x[n-1])
α = τ / (τ + dt)     τ = constante de tiempo (0.1–0.5s)
```

### 2. Filtro de Kalman
Para cada eje del giroscopio: estima la orientación real filtrando ruido del sensor.
```
Predicción:   X̂ = A·X + B·u
              P = A·P·Aᵀ + Q
Corrección:   K = P·Hᵀ / (H·P·Hᵀ + R)
              X = X̂ + K·(z - H·X̂)
              P = (I - K·H)·P
```

### 3. Filtro Complementario
Fusión de acelerómetro y giroscopio para ángulos de orientación:
```
angle = α * (angle + gyro * dt) + (1-α) * accel_angle
α = 0.98  (peso al giroscopio en movimiento rápido)
```

### 4. Media Móvil (Moving Average)
Suavizado adicional opcional de ventana N=4.

---

## Datos Capturados por Muestra

Cada muestra es una fila CSV con los siguientes campos:

```
timestamp_ms, ax, ay, az, gx, gy, gz, roll, pitch, yaw, ax_filt, ay_filt, az_filt
```

| Campo | Descripción | Unidades |
|---|---|---|
| `timestamp_ms` | Tiempo desde inicio de captura | ms |
| `ax, ay, az` | Aceleración cruda | m/s² o g |
| `gx, gy, gz` | Velocidad angular cruda | °/s |
| `roll, pitch, yaw` | Ángulos Euler (filtro complementario) | grados |
| `ax_filt, ay_filt, az_filt` | Aceleración filtrada (paso alto) | g |

**Frecuencia de muestreo:** 100 Hz (10ms por muestra)

---

## Uso del Firmware

1. Cargar `magic_wand_capture.ino` en el ESP32-S3
2. Abrir Monitor Serial a **115200 baud**
3. **Presionar** el botón → comienza a capturar (LED enciende)
4. **Realizar el gesto** con la varita
5. **Soltar** el botón → detiene la captura (LED apaga)
6. Los datos se imprimen en serial en formato CSV

### Formato de salida Serial:
```
#START_GESTURE
0,0.012,-0.003,9.81,0.1,-0.2,0.05,0.0,0.0,0.0,0.012,-0.003,0.001
10,0.045,0.122,9.75,1.2,3.5,-0.8,0.5,1.2,0.2,...
...
#END_GESTURE
```

---

## Script de Captura Python

Ejecutar en la PC mientras el ESP32 está conectado por USB:

```bash
python serial_capture.py --port /dev/ttyUSB0 --gesture circle --samples 50
```

Los datos se guardan automáticamente en:
```
../phase2_dataset/raw_data/<gesto>/sample_<N>.csv
```

---

## Recomendaciones de Captura

- Capturar mínimo **50 muestras por gesto** (idealmente 100+)
- Variar velocidad, amplitud y orientación del gesto
- Hacer el gesto en **diferentes posiciones** (sentado, de pie)
- Incluir muestras de **distintos usuarios** si es posible
- Duración recomendada por gesto: **0.5 a 2 segundos**

---

## Librerías Arduino Requeridas

```
Adafruit MPU6050        (v2.2.x)
Adafruit Unified Sensor (v1.1.x)
Wire (incluida en ESP32 core)
```
