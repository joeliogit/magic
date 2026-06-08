# Diccionario de Gestos

## Convenciones de Captura

- **Punto de inicio:** varita apuntando al frente, en posición neutra
- **Velocidad:** moderada (no muy lenta ni muy rápida)
- **Amplitud:** ~20-40 cm de desplazamiento para gestos de traslación
- **Duración típica:** 0.5 a 1.5 segundos

---

## Gestos Definidos

### 0. ⭕ CIRCLE — Círculo
**Descripción:** Trazar un círculo en el aire con la punta de la varita (sentido horario desde el frente).

**Perfil de señal esperado:**
- `ax_f` y `ay_f`: oscilación sinusoidal desfasada 90°
- `gx`, `gy`: cambios cíclicos
- Roll y Pitch: variaciones continuas

**Acción asignada:** Toggle TV (encender/apagar)

**Variaciones permitidas:**
- Horario o antihorario (el modelo las distingue)
- Tamaño del círculo (capturar muestras de diferentes tamaños)

---

### 1. ⬛ SQUARE — Cuadrado
**Descripción:** Trazar un cuadrado en el aire (4 movimientos rectos con pausas entre ellos).

**Perfil de señal esperado:**
- Picos abruptos en `ax_f` y `ay_f` por los movimientos rectos
- Pausas breves (casi estacionario) en las esquinas
- 4 pulsos de aceleración distintos

**Acción asignada:** Volumen + de TV

**Tip de captura:** Los 4 lados deben ser perceptibles; no hacer el cuadrado demasiado rápido.

---

### 2. ⚡ ZAP — Lanza (Expelliarmus)
**Descripción:** Movimiento rápido hacia adelante con la punta (como lanzar un hechizo). Adelante → retorno rápido.

**Perfil de señal esperado:**
- Pico grande en `az_f` (eje longitudinal de la varita)
- Duración corta (200-500ms)
- Desaceleración al final

**Acción asignada:** Encender A/C

---

### 3. ➡️ LEFT_RIGHT — Izquierda a Derecha
**Descripción:** Movimiento horizontal, de izquierda a derecha (un solo barrido).

**Perfil de señal esperado:**
- Pico en `ax_f` (eje horizontal) positivo
- Mínima variación en `ay_f` (eje vertical)
- Roll relativamente estable

**Acción asignada:** Canal siguiente (TV)

---

### 4. ⬇️ UP_DOWN — Arriba a Abajo
**Descripción:** Movimiento vertical, de arriba hacia abajo (un solo barrido).

**Perfil de señal esperado:**
- Pico en `ay_f` (eje vertical) negativo
- Mínima variación en `ax_f`
- Pitch varía notablemente

**Acción asignada:** Canal anterior (TV)

---

### 5. ⚡ ZIGZAG — Zigzag
**Descripción:** Movimiento en zigzag: izq-der-izq (o der-izq-der). Al menos 2 cambios de dirección.

**Perfil de señal esperado:**
- Alternancia de picos positivos y negativos en `ax_f`
- Mínimo 2-3 ciclos visibles
- Similar a dibujar una "Z" o "S" en el aire

**Acción asignada:** Toggle foco WiFi sala

---

### 6. 🌀 SPIRAL — Espiral
**Descripción:** Movimiento circular con avance progresivo (como abrir un portal). Círculo que se agranda o se mueve hacia adelante.

**Perfil de señal esperado:**
- Combinación de oscilación circular + componente de avance en `az_f`
- Más complejo que el círculo simple

**Acción asignada:** Escena Alexa "Buenas noches"

---

### 7. 😶 IDLE — Sin gesto (clase negativa)
**Descripción:** Quieto, sin movimiento intencional. Pequeños temblores de la mano.

**Por qué capturar IDLE:**
- Evitar falsos positivos cuando la varita está en reposo
- El modelo debe clasificar correctamente "no hay gesto"

**Acción asignada:** Ninguna (ignorar)

---

## Metas de Dataset por Gesto

| Gesto | Muestras Mínimas | Muestras Objetivo |
|---|---|---|
| circle | 50 | 100+ |
| square | 50 | 100+ |
| zap | 50 | 100+ |
| left_right | 50 | 100+ |
| up_down | 50 | 100+ |
| zigzag | 50 | 100+ |
| spiral | 50 | 100+ |
| idle | 100 | 200+ |

> **Nota:** Capturar idle con el doble de muestras para que el modelo no sea "propenso" a clasificar reposos como gestos.

---

## Estrategia de Aumentación de Datos

Para compensar la escasez de muestras reales, `build_dataset.py` aplica:

1. **Ruido Gaussiano** (σ=0.02): simula variabilidad del sensor
2. **Escala aleatoria** (±20%): simula gestos de diferente amplitud
3. **Sliding window**: múltiples ventanas de una captura larga
4. **Resample** a longitud fija: normaliza la velocidad del gesto

---

## Agregar Nuevos Gestos

1. Elegir un nombre descriptivo (ej: `double_tap`)
2. Agregar a `VALID_GESTURES` en `serial_capture.py`
3. Crear carpeta `raw_data/double_tap/`
4. Capturar mínimo 50 muestras
5. Agregar a `GESTURE_LABELS` en `build_dataset.py`
6. Re-entrenar el modelo en Google Colab
7. Asignar acción en `executeGestureAction()` del firmware
