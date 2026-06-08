# Fase 2 — Construcción del Dataset

## Objetivo

Tomar los CSVs capturados en la Fase 1 y construir un dataset listo para entrenar la red neuronal: con ventaneo temporal, normalización, aumentación de datos y split train/test.

---

## Estructura de Carpetas

```
phase2_dataset/
├── raw_data/
│   ├── circle/
│   │   ├── sample_1.csv
│   │   ├── sample_2.csv
│   │   └── ...
│   ├── square/
│   ├── zap/
│   ├── left_right/
│   ├── up_down/
│   ├── zigzag/
│   ├── spiral/
│   └── idle/
├── processed/
│   ├── dataset.npz       ← Dataset listo para Colab
│   └── dataset_meta.json ← Metadatos del dataset
├── build_dataset.py
└── visualize_gestures.py
```

---

## Proceso de Construcción

### 1. Verificar muestras capturadas
```bash
python serial_capture.py --stats
```

### 2. Visualizar señales para verificar calidad
```bash
# Ver todos los gestos (primera muestra de cada uno)
python visualize_gestures.py --all

# Ver un gesto específico
python visualize_gestures.py --gesture circle --sample 1

# Guardar gráficas
python visualize_gestures.py --gesture circle --save
```

**¿Qué buscar en las gráficas?**
- Señal limpia, sin picos extraños (outliers)
- Patrón reconocible para cada gesto
- Sin DC excesivo (el filtro paso alto lo elimina)
- Duración consistente por tipo de gesto

### 3. Construir el dataset
```bash
# Con parámetros por defecto (ventana=100, stride=10)
python build_dataset.py

# Personalizado
python build_dataset.py --window 80 --stride 8 --normalize znorm

# Sin aumentación (para comparar)
python build_dataset.py --no-augment
```

### 4. Verificar el dataset generado
```python
import numpy as np
data = np.load('processed/dataset.npz', allow_pickle=True)
print(data['X_train'].shape)  # (N, 100, 9)
print(data['labels'])         # ['circle', 'idle', ...]
```

---

## Técnicas de Preprocesamiento

### Ventaneo Deslizante (Sliding Window)
Convierte una secuencia larga en múltiples ventanas de longitud fija:

```
Secuencia original: [━━━━━━━━━━━━━━━━━━━━━━━━━━━━━]  (200 muestras)

Ventana 1: [━━━━━━━━━━]  (muestras 0-99)
Ventana 2:    [━━━━━━━━━━]  (muestras 10-109)
Ventana 3:       [━━━━━━━━━━]  (muestras 20-119)
...
```

**Ventaja:** Aumenta artificialmente el número de muestras de entrenamiento.

### Normalización Z-Score (por defecto)
```
z = (x - μ) / σ
```
- `μ` = media de cada feature en la ventana
- `σ` = desviación estándar de cada feature en la ventana
- Hace la señal media-cero y varianza-unitaria
- Robusta a diferentes escalas de velocidad y amplitud

### Resample a longitud fija
Gestos de diferentes duraciones se interpolan a `window_size=100`:
```python
# Interpolación lineal por eje
x_new = np.interp(new_t, old_t, data[:, feature])
```
**Por qué:** La red neuronal espera tensores de forma fija `(100, 9)`.

### Aumentación de Datos
| Técnica | Factor | Beneficio |
|---|---|---|
| Ruido gaussiano (σ=0.02) | ×2 | Robustez a ruido del sensor |
| Escala aleatoria (±20%) | ×1 | Diferentes amplitudes de gesto |
| Sliding window (stride=10) | Variable | Más muestras por captura |

---

## Parámetros Recomendados

| Parámetro | Valor | Rango |
|---|---|---|
| `window` | 100 (1 seg) | 50-150 |
| `stride` | 10 (100ms) | 5-20 |
| `normalize` | znorm | znorm, minmax |
| `test_split` | 0.2 (20%) | 0.15-0.3 |

---

## Dependencias Python

```bash
pip install numpy pandas scikit-learn matplotlib
```

---

## Salida del Script

```
🪄  Magic Wand — Construcción del Dataset
   Ventana:     100 muestras (1000ms)
   Stride:      10 muestras

📂 circle: 450 ventanas generadas de 50 archivos
📂 square: 423 ventanas generadas de 47 archivos
📂 zap: 468 ventanas generadas de 52 archivos
...

✅ Dataset generado:
   Shape X: (3240, 100, 9)
   Shape y: (3240,)
   Clases:  ['circle', 'idle', 'left_right', 'spiral', 'square', 'up_down', 'zap', 'zigzag']

   Train: 2592 muestras
   Test:  648 muestras

💾 Dataset guardado en: processed/dataset.npz
🚀 Siguiente paso: Abrir Magic_Wand_Training.ipynb en Google Colab
```
