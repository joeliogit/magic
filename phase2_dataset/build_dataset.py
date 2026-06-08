#!/usr/bin/env python3
"""
Magic Wand — Fase 2: Construcción del Dataset
Lee los CSVs crudos, aplica ventaneo, normalización y genera dataset.npz

Uso:
    python build_dataset.py
    python build_dataset.py --window 100 --stride 10 --output processed/dataset.npz
"""

import os
import sys
import json
import argparse
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# ── Configuración ──
RAW_DATA_DIR  = os.path.join(os.path.dirname(__file__), 'raw_data')
OUTPUT_DIR    = os.path.join(os.path.dirname(__file__), 'processed')

# Columnas que se usarán como features
# Usar aceleración filtrada + giroscopio + ángulos
FEATURE_COLS = ['ax_f', 'ay_f', 'az_f', 'gx', 'gy', 'gz', 'roll', 'pitch', 'yaw']

# Gestos a incluir (deben coincidir con las carpetas en raw_data/)
GESTURE_LABELS = [
    "circle",
    "square",
    "zap",
    "left_right",
    "up_down",
    "zigzag",
    "spiral",
    "idle"
]

def load_csv(filepath: str) -> pd.DataFrame | None:
    """Carga un CSV de muestra y valida su estructura."""
    try:
        df = pd.read_csv(filepath)
        # Verificar que tiene las columnas necesarias
        missing = [c for c in FEATURE_COLS if c not in df.columns]
        if missing:
            print(f"  ⚠️  {filepath}: columnas faltantes {missing}")
            return None
        if len(df) < 10:
            print(f"  ⚠️  {filepath}: muy pocas filas ({len(df)})")
            return None
        return df
    except Exception as e:
        print(f"  ❌ Error leyendo {filepath}: {e}")
        return None


def normalize_length(data: np.ndarray, target_len: int) -> np.ndarray:
    """
    Ajusta la longitud de una secuencia al target usando interpolación.
    Permite comparar gestos de diferentes duraciones.
    """
    current_len = data.shape[0]
    if current_len == target_len:
        return data
    
    # Interpolación lineal por eje
    x_old = np.linspace(0, 1, current_len)
    x_new = np.linspace(0, 1, target_len)
    normalized = np.zeros((target_len, data.shape[1]))
    for col in range(data.shape[1]):
        normalized[:, col] = np.interp(x_new, x_old, data[:, col])
    return normalized


def sliding_window(data: np.ndarray, window: int, stride: int) -> list[np.ndarray]:
    """Genera ventanas deslizantes de una secuencia."""
    windows = []
    n = data.shape[0]
    for start in range(0, n - window + 1, stride):
        windows.append(data[start:start + window])
    return windows


def znorm(x: np.ndarray) -> np.ndarray:
    """Normalización Z-score por feature (columna)."""
    mean = x.mean(axis=0)
    std  = x.std(axis=0) + 1e-8  # evitar división por cero
    return (x - mean) / std


def build_dataset(raw_dir: str, window_size: int, stride: int,
                  normalize: str = 'znorm', augment: bool = True) -> tuple:
    """
    Construye el dataset a partir de los CSVs crudos.
    
    Returns:
        X: np.ndarray (N, window_size, n_features)
        y: np.ndarray (N,) — etiquetas enteras
        labels: list[str] — nombre de cada clase
    """
    X_list = []
    y_list = []
    label_encoder = LabelEncoder()
    
    found_gestures = []
    
    # ── Cargar todos los gestos disponibles ──
    for gesture in GESTURE_LABELS:
        gesture_dir = os.path.join(raw_dir, gesture)
        if not os.path.exists(gesture_dir):
            continue
        
        csv_files = sorted(Path(gesture_dir).glob("*.csv"))
        if not csv_files:
            continue
        
        found_gestures.append(gesture)
        n_loaded = 0
        
        print(f"\n📂 {gesture}: ", end='')
        
        for csv_path in csv_files:
            df = load_csv(str(csv_path))
            if df is None:
                continue
            
            # Extraer features
            data = df[FEATURE_COLS].values.astype(np.float32)
            
            # Reemplazar NaN con interpolación
            data = pd.DataFrame(data).interpolate(method='linear').fillna(0).values
            
            # Normalización
            if normalize == 'znorm':
                data = znorm(data)
            elif normalize == 'minmax':
                dmin = data.min(axis=0)
                dmax = data.max(axis=0)
                data = (data - dmin) / (dmax - dmin + 1e-8)
            
            # Generar ventanas deslizantes
            windows = sliding_window(data, window_size, stride)
            
            # También agregar la secuencia completa normalizada a target_len
            full = normalize_length(data, window_size)
            windows.append(full)
            
            for w in windows:
                X_list.append(w)
                y_list.append(gesture)
                n_loaded += 1
            
            # ── Aumentación de datos ──
            if augment:
                # 1. Ruido gaussiano
                for _ in range(2):
                    noisy = data + np.random.normal(0, 0.02, data.shape)
                    full_noisy = normalize_length(noisy, window_size)
                    X_list.append(full_noisy)
                    y_list.append(gesture)
                    n_loaded += 1
                
                # 2. Escala aleatoria (simula diferentes amplitudes de gesto)
                scale = np.random.uniform(0.8, 1.2)
                scaled = data * scale
                full_scaled = normalize_length(scaled, window_size)
                X_list.append(full_scaled)
                y_list.append(gesture)
                n_loaded += 1
        
        print(f"{n_loaded} ventanas generadas de {len(csv_files)} archivos")
    
    if not found_gestures:
        print("❌ No se encontraron datos. Ejecuta la Fase 1 primero.")
        sys.exit(1)
    
    # Convertir a numpy
    X = np.array(X_list, dtype=np.float32)  # (N, window, features)
    
    # Codificar etiquetas
    label_encoder.fit(found_gestures)
    y = label_encoder.transform(y_list)
    
    return X, y, list(label_encoder.classes_)


def main():
    parser = argparse.ArgumentParser(description='Magic Wand — Builder del Dataset')
    parser.add_argument('--window', type=int, default=100,
                        help='Tamaño de ventana temporal (default: 100 = 1 segundo @ 100Hz)')
    parser.add_argument('--stride', type=int, default=10,
                        help='Paso del sliding window (default: 10 = 100ms)')
    parser.add_argument('--normalize', choices=['znorm', 'minmax', 'none'], default='znorm',
                        help='Tipo de normalización (default: znorm)')
    parser.add_argument('--no-augment', action='store_true',
                        help='Deshabilitar aumentación de datos')
    parser.add_argument('--output', type=str,
                        default=os.path.join(OUTPUT_DIR, 'dataset.npz'),
                        help='Archivo de salida .npz')
    parser.add_argument('--test-split', type=float, default=0.2,
                        help='Fracción para conjunto de prueba (default: 0.2)')
    
    args = parser.parse_args()
    
    print("🪄  Magic Wand — Construcción del Dataset")
    print(f"   Ventana:     {args.window} muestras ({args.window * 10}ms)")
    print(f"   Stride:      {args.stride} muestras")
    print(f"   Normaliz.:   {args.normalize}")
    print(f"   Aumentación: {'No' if args.no_augment else 'Sí'}")
    print(f"   Features:    {FEATURE_COLS}")
    
    # Construir dataset
    X, y, labels = build_dataset(
        raw_dir    = RAW_DATA_DIR,
        window_size = args.window,
        stride     = args.stride,
        normalize  = args.normalize,
        augment    = not args.no_augment
    )
    
    print(f"\n✅ Dataset generado:")
    print(f"   Shape X: {X.shape}")
    print(f"   Shape y: {y.shape}")
    print(f"   Clases:  {labels}")
    
    # Distribución de clases
    print("\n📊 Distribución de clases:")
    for i, label in enumerate(labels):
        n = np.sum(y == i)
        print(f"   {label:<15} {n:>5} muestras")
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_split, random_state=42, stratify=y
    )
    
    print(f"\n   Train: {len(X_train)} muestras")
    print(f"   Test:  {len(X_test)} muestras")
    
    # Guardar dataset
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    np.savez_compressed(
        args.output,
        X_train = X_train,
        X_test  = X_test,
        y_train = y_train,
        y_test  = y_test,
        labels  = np.array(labels)
    )
    
    # Guardar metadatos
    meta_path = args.output.replace('.npz', '_meta.json')
    meta = {
        'window_size':  args.window,
        'stride':       args.stride,
        'normalize':    args.normalize,
        'features':     FEATURE_COLS,
        'labels':       labels,
        'n_classes':    len(labels),
        'n_features':   len(FEATURE_COLS),
        'n_train':      int(len(X_train)),
        'n_test':       int(len(X_test)),
        'shape':        list(X.shape),
    }
    with open(meta_path, 'w') as f:
        json.dump(meta, f, indent=2)
    
    print(f"\n💾 Dataset guardado en: {args.output}")
    print(f"   Metadatos en:        {meta_path}")
    print("\n🚀 Siguiente paso: Abrir Magic_Wand_Training.ipynb en Google Colab")


if __name__ == "__main__":
    main()
