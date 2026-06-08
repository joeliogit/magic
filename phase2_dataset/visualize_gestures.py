#!/usr/bin/env python3
"""
Magic Wand — Visualizador de Gestos
Muestra gráficas de las señales capturadas para verificar calidad.

Uso:
    python visualize_gestures.py                     # Visualiza todos los gestos
    python visualize_gestures.py --gesture circle    # Solo un gesto
    python visualize_gestures.py --sample 3          # Muestra específica
"""

import os
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from pathlib import Path

RAW_DATA_DIR = os.path.join(os.path.dirname(__file__), 'raw_data')

FEATURE_COLS = ['ax_f', 'ay_f', 'az_f', 'gx', 'gy', 'gz', 'roll', 'pitch', 'yaw']

COLORS = {
    'ax_f':  '#FF6B6B',
    'ay_f':  '#4ECDC4',
    'az_f':  '#45B7D1',
    'gx':    '#FFA07A',
    'gy':    '#98D8C8',
    'gz':    '#C3B1E1',
    'roll':  '#FFD93D',
    'pitch': '#6BCB77',
    'yaw':   '#FF922B',
}


def plot_gesture(csv_path: str, title: str = None, save_path: str = None):
    """Genera gráfica completa de una muestra de gesto."""
    df = pd.read_csv(csv_path)
    
    t = df['timestamp_ms'].values
    
    fig = plt.figure(figsize=(16, 10), facecolor='#1a1a2e')
    fig.suptitle(title or os.path.basename(csv_path),
                 color='white', fontsize=14, fontweight='bold')
    
    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.5, wspace=0.35)
    
    # Fila 1: Aceleración filtrada
    ax1 = fig.add_subplot(gs[0, :])
    ax1.set_facecolor('#16213e')
    ax1.set_title('Aceleración Filtrada (Paso Alto)', color='#aaaaaa', fontsize=10)
    for col, label in [('ax_f', 'X'), ('ay_f', 'Y'), ('az_f', 'Z')]:
        if col in df.columns:
            ax1.plot(t, df[col], color=COLORS[col], label=f'a{label}', linewidth=1.5)
    ax1.legend(facecolor='#1a1a2e', labelcolor='white', fontsize=8)
    ax1.tick_params(colors='#aaaaaa')
    ax1.set_xlabel('Tiempo (ms)', color='#aaaaaa', fontsize=8)
    ax1.set_ylabel('g', color='#aaaaaa', fontsize=8)
    ax1.grid(color='#333355', alpha=0.5)
    for spine in ax1.spines.values():
        spine.set_edgecolor('#333355')
    
    # Fila 2: Giroscopio
    ax2 = fig.add_subplot(gs[1, :])
    ax2.set_facecolor('#16213e')
    ax2.set_title('Giroscopio', color='#aaaaaa', fontsize=10)
    for col, label in [('gx', 'X'), ('gy', 'Y'), ('gz', 'Z')]:
        if col in df.columns:
            ax2.plot(t, df[col], color=COLORS[col], label=f'g{label}', linewidth=1.5)
    ax2.legend(facecolor='#1a1a2e', labelcolor='white', fontsize=8)
    ax2.tick_params(colors='#aaaaaa')
    ax2.set_xlabel('Tiempo (ms)', color='#aaaaaa', fontsize=8)
    ax2.set_ylabel('°/s', color='#aaaaaa', fontsize=8)
    ax2.grid(color='#333355', alpha=0.5)
    for spine in ax2.spines.values():
        spine.set_edgecolor('#333355')
    
    # Fila 3: Orientación (Kalman)
    ax3 = fig.add_subplot(gs[2, :])
    ax3.set_facecolor('#16213e')
    ax3.set_title('Orientación (Filtro Kalman)', color='#aaaaaa', fontsize=10)
    for col, label in [('roll', 'Roll'), ('pitch', 'Pitch'), ('yaw', 'Yaw')]:
        if col in df.columns:
            ax3.plot(t, df[col], color=COLORS[col], label=label, linewidth=1.5)
    ax3.legend(facecolor='#1a1a2e', labelcolor='white', fontsize=8)
    ax3.tick_params(colors='#aaaaaa')
    ax3.set_xlabel('Tiempo (ms)', color='#aaaaaa', fontsize=8)
    ax3.set_ylabel('grados', color='#aaaaaa', fontsize=8)
    ax3.grid(color='#333355', alpha=0.5)
    for spine in ax3.spines.values():
        spine.set_edgecolor('#333355')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=100, bbox_inches='tight', facecolor='#1a1a2e')
        print(f"   Guardado: {save_path}")
    else:
        plt.show()
    plt.close()


def plot_all_gestures_overview(raw_dir: str):
    """Vista general de todos los gestos disponibles."""
    gestures = [d for d in os.listdir(raw_dir) 
                if os.path.isdir(os.path.join(raw_dir, d))]
    
    if not gestures:
        print("❌ No hay datos. Ejecuta la Fase 1 primero.")
        return
    
    print(f"\n📊 Gestos encontrados: {gestures}\n")
    
    for gesture in sorted(gestures):
        gesture_dir = os.path.join(raw_dir, gesture)
        csv_files = sorted(Path(gesture_dir).glob("*.csv"))
        
        if not csv_files:
            continue
        
        print(f"📂 {gesture}: {len(csv_files)} muestras")
        
        # Visualizar primera muestra de cada gesto
        csv_path = str(csv_files[0])
        plot_gesture(csv_path, title=f"Gesto: {gesture.upper()} — Muestra 1")


def main():
    parser = argparse.ArgumentParser(description='Magic Wand — Visualizador de Gestos')
    parser.add_argument('--gesture', type=str, default=None,
                        help='Gesto específico a visualizar')
    parser.add_argument('--sample', type=int, default=1,
                        help='Número de muestra a visualizar (default: 1)')
    parser.add_argument('--all', action='store_true',
                        help='Visualizar primera muestra de todos los gestos')
    parser.add_argument('--save', action='store_true',
                        help='Guardar las gráficas en lugar de mostrarlas')
    
    args = parser.parse_args()
    
    print("🪄  Magic Wand — Visualizador de Gestos")
    
    if args.all or args.gesture is None:
        plot_all_gestures_overview(RAW_DATA_DIR)
    else:
        gesture_dir = os.path.join(RAW_DATA_DIR, args.gesture)
        if not os.path.exists(gesture_dir):
            print(f"❌ No se encontró el gesto '{args.gesture}'")
            return
        
        csv_path = os.path.join(gesture_dir, f"sample_{args.sample}.csv")
        if not os.path.exists(csv_path):
            print(f"❌ No se encontró la muestra {args.sample}")
            return
        
        save_path = None
        if args.save:
            save_path = os.path.join(gesture_dir, f"sample_{args.sample}_plot.png")
        
        plot_gesture(csv_path,
                    title=f"Gesto: {args.gesture.upper()} — Muestra {args.sample}",
                    save_path=save_path)


if __name__ == "__main__":
    main()
