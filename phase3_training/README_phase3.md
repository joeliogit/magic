# Fase 3 — Entrenamiento de la Red Neuronal

## Objetivo

Entrenar un modelo de clasificación de gestos usando **CNN-1D + LSTM** con TensorFlow/Keras en Google Colab, cuantizarlo a TensorFlow Lite, y convertirlo a un array C para embebido en el ESP32-S3.

---

## Arquitectura del Modelo

```
Input: (window_size=100, n_features=9)
       ↓
Conv1D(32, kernel=3, ReLU) + BatchNorm
       ↓
Conv1D(64, kernel=3, ReLU) + BatchNorm + MaxPool
       ↓
Conv1D(64, kernel=3, ReLU) + BatchNorm
       ↓
LSTM(64, return_sequences=True)
       ↓
LSTM(32)
       ↓
Dense(64, ReLU) + Dropout(0.3)
       ↓
Dense(n_classes, Softmax)

Output: Probabilidad por clase de gesto
```

**Por qué CNN + LSTM:**
- Las Conv1D extraen características locales del movimiento (aceleraciones puntuales)
- Las LSTM capturan la dinámica temporal del gesto (secuencia completa)
- Juntas son robustas a variaciones de velocidad y amplitud

---

## Pasos en Google Colab

### 1. Subir el Dataset
```python
from google.colab import files
uploaded = files.upload()  # Subir dataset.npz
```

### 2. Cargar y Explorar
```python
data = np.load('dataset.npz', allow_pickle=True)
X_train = data['X_train']  # (N, 100, 9)
y_train = data['y_train']
labels  = list(data['labels'])
```

### 3. Entrenamiento
- Early stopping con paciencia 20 epochs
- ReduceLROnPlateau para ajuste automático del learning rate
- Callbacks de checkpoint para guardar mejor modelo

### 4. Evaluación
- Accuracy en train/test
- Matriz de confusión
- F1-score por clase

### 5. Cuantización → TFLite
```python
converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
# Cuantización INT8 completa (para ESP32 con aceleración)
converter.representative_dataset = rep_dataset
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
tflite_model = converter.convert()
```

### 6. Conversión a Array C
```bash
xxd -i model_quantized.tflite > gesture_model.h
```

---

## Tamaño Esperado del Modelo

| Versión | Parámetros aprox. | Tamaño | Destino |
|---|---|---|---|
| Full (Float32) | ~150K | ~600 KB | Raspberry Pi |
| TFLite Float32 | ~150K | ~300 KB | Raspberry Pi |
| TFLite INT8 | ~150K | ~80-120 KB | **ESP32-S3** (recomendado) |
| TFLite INT8 tiny | ~30K | ~30-50 KB | ESP32-S3 (reducido) |

**El ESP32-S3 tiene 8MB de Flash y 512KB de PSRAM**, por lo que el modelo INT8 debería caber perfectamente.

---

## Métricas Objetivo

| Métrica | Mínimo Aceptable | Objetivo |
|---|---|---|
| Accuracy general | 85% | >95% |
| F1-score por clase | 0.80 | >0.90 |
| Latencia inferencia | <200ms | <50ms |
| Falsos positivos | <5% | <2% |

---

## Flujo de Decisión: ESP32 vs Raspberry Pi

```
Modelo INT8 < 120KB  →  Inferencia en ESP32-S3 (standalone)
Modelo INT8 > 120KB  →  ESP32 envía datos via ESP-NOW a Raspberry Pi
                         Raspberry Pi hace inferencia y envía comando de vuelta
```

---

## Librerías Google Colab

```python
# En Colab ya está disponible:
import tensorflow as tf
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix
```
