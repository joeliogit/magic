#!/usr/bin/env python3
"""
Magic Wand — Raspberry Pi Bridge Server
Recibe datos del ESP32 via ESP-NOW (a través de adaptador WiFi),
ejecuta inferencia con el modelo TFLite, y devuelve el resultado.

Requisitos:
    pip install numpy tflite-runtime

Uso:
    python inference_server.py --model ../phase3_training/models/model_quantized.tflite
"""

import socket
import struct
import json
import argparse
import numpy as np
import threading
import time
import os
import sys

try:
    import tflite_runtime.interpreter as tflite
    TFLITE_AVAILABLE = True
except ImportError:
    try:
        import tensorflow as tf
        tflite = tf.lite
        TFLITE_AVAILABLE = True
    except ImportError:
        print("⚠️  TFLite no disponible. Instalar: pip install tflite-runtime")
        TFLITE_AVAILABLE = False

# ── Configuración ──
UDP_PORT     = 5005   # Puerto UDP para recibir datos del ESP32
BUFFER_SIZE  = 8192
WINDOW_SIZE  = 100
N_FEATURES   = 9

FEATURE_COLS = ['ax_f', 'ay_f', 'az_f', 'gx', 'gy', 'gz', 'roll', 'pitch', 'yaw']
CONFIDENCE_THRESHOLD = 0.80


class GestureInferenceServer:
    def __init__(self, model_path: str, labels_path: str = None):
        self.model_path   = model_path
        self.interpreter  = None
        self.labels       = []
        self.input_details  = None
        self.output_details = None
        
        self._load_model()
        self._load_labels(labels_path)
    
    def _load_model(self):
        if not TFLITE_AVAILABLE:
            print("❌ TFLite no disponible")
            return
        
        if not os.path.exists(self.model_path):
            print(f"❌ Modelo no encontrado: {self.model_path}")
            print("   Ejecuta la Fase 3 en Google Colab primero")
            return
        
        self.interpreter = tflite.Interpreter(model_path=self.model_path)
        self.interpreter.allocate_tensors()
        self.input_details  = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        
        print(f"✅ Modelo cargado: {self.model_path}")
        print(f"   Input:  {self.input_details[0]['shape']}")
        print(f"   Output: {self.output_details[0]['shape']}")
    
    def _load_labels(self, labels_path: str):
        if labels_path and os.path.exists(labels_path):
            with open(labels_path) as f:
                data = json.load(f)
                self.labels = data.get('labels', [])
        else:
            # Labels por defecto
            self.labels = ['circle', 'square', 'zap', 'left_right',
                          'up_down', 'zigzag', 'spiral', 'idle']
        print(f"   Labels: {self.labels}")
    
    def preprocess(self, data: np.ndarray) -> np.ndarray:
        """Preprocesa los datos para la inferencia."""
        # Resample a WINDOW_SIZE si es necesario
        if data.shape[0] != WINDOW_SIZE:
            x_old = np.linspace(0, 1, data.shape[0])
            x_new = np.linspace(0, 1, WINDOW_SIZE)
            resampled = np.zeros((WINDOW_SIZE, N_FEATURES))
            for col in range(N_FEATURES):
                resampled[:, col] = np.interp(x_new, x_old, data[:, col])
            data = resampled
        
        # Normalización Z-score
        mean = data.mean(axis=0)
        std  = data.std(axis=0) + 1e-8
        data = (data - mean) / std
        
        return data.astype(np.float32)
    
    def infer(self, raw_data: np.ndarray) -> tuple:
        """
        Ejecuta inferencia.
        Returns: (gesture_id, confidence, gesture_name)
        """
        if self.interpreter is None:
            return -1, 0.0, "unknown"
        
        try:
            data = self.preprocess(raw_data)
            
            # Agregar dimensión batch: (1, 100, 9)
            input_data = np.expand_dims(data, axis=0)
            
            self.interpreter.set_tensor(
                self.input_details[0]['index'], input_data
            )
            self.interpreter.invoke()
            
            output = self.interpreter.get_tensor(
                self.output_details[0]['index']
            )[0]
            
            gesture_id = int(np.argmax(output))
            confidence = float(output[gesture_id])
            
            if confidence < CONFIDENCE_THRESHOLD:
                return -1, confidence, "unknown"
            
            gesture_name = self.labels[gesture_id] if gesture_id < len(self.labels) else "unknown"
            return gesture_id, confidence, gesture_name
        
        except Exception as e:
            print(f"❌ Error en inferencia: {e}")
            return -1, 0.0, "error"


class ESPNowBridgeServer:
    """Servidor UDP que simula el bridge ESP-NOW via WiFi."""
    
    def __init__(self, inference_server: GestureInferenceServer, port: int = UDP_PORT):
        self.inference = inference_server
        self.port      = port
        self.running   = False
        self.sock      = None
    
    def start(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('0.0.0.0', self.port))
        self.sock.settimeout(1.0)
        self.running = True
        
        print(f"\n🚀 Servidor bridge escuchando en UDP:{self.port}")
        print("   Esperando datos del ESP32-S3...\n")
        
        while self.running:
            try:
                data, addr = self.sock.recvfrom(BUFFER_SIZE)
                self._handle_packet(data, addr)
            except socket.timeout:
                pass
            except Exception as e:
                print(f"❌ Error servidor: {e}")
        
        self.sock.close()
    
    def _handle_packet(self, raw: bytes, addr: tuple):
        """Procesa un paquete recibido del ESP32."""
        if len(raw) < 4:
            return
        
        msg_type = raw[0]
        
        if msg_type == 1:  # Solicitud de inferencia
            n_samples = struct.unpack('<H', raw[1:3])[0]
            print(f"📡 Datos recibidos de {addr[0]}: {n_samples} muestras")
            
            # Parsear datos IMU (n_samples × 9 floats)
            float_data_start = 3
            expected_bytes = n_samples * N_FEATURES * 4
            
            if len(raw) < float_data_start + expected_bytes:
                print(f"⚠️  Paquete incompleto: {len(raw)} bytes")
                return
            
            floats = struct.unpack(f'<{n_samples * N_FEATURES}f',
                                  raw[float_data_start:float_data_start + expected_bytes])
            imu_data = np.array(floats).reshape(n_samples, N_FEATURES)
            
            # Inferencia
            t0 = time.time()
            gesture_id, confidence, gesture_name = self.inference.infer(imu_data)
            latency = (time.time() - t0) * 1000
            
            print(f"   🧠 Resultado: {gesture_name} ({confidence*100:.1f}%) — {latency:.1f}ms")
            
            # Enviar respuesta
            response = self._build_response(gesture_id, confidence, gesture_name)
            self.sock.sendto(response, addr)
    
    def _build_response(self, gesture_id: int, confidence: float, name: str) -> bytes:
        """Construye el paquete de respuesta."""
        name_bytes = name.encode('utf-8')[:15].ljust(16, b'\x00')
        return struct.pack('<Bbf', 2, gesture_id, confidence) + name_bytes
    
    def stop(self):
        self.running = False


def main():
    parser = argparse.ArgumentParser(description='Magic Wand — Raspberry Pi Inference Server')
    parser.add_argument('--model',
                        default=os.path.join(os.path.dirname(__file__), '..',
                                           'phase3_training', 'models',
                                           'model_quantized.tflite'),
                        help='Ruta al modelo TFLite')
    parser.add_argument('--labels',
                        default=os.path.join(os.path.dirname(__file__), '..',
                                           'phase3_training', 'models',
                                           'model_labels.json'),
                        help='Ruta a las etiquetas JSON')
    parser.add_argument('--port', type=int, default=UDP_PORT,
                        help=f'Puerto UDP (default: {UDP_PORT})')
    
    args = parser.parse_args()
    
    print("🪄  Magic Wand — Raspberry Pi Bridge Server")
    print("=" * 50)
    
    inference = GestureInferenceServer(
        model_path  = args.model,
        labels_path = args.labels
    )
    
    server = ESPNowBridgeServer(inference, port=args.port)
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n🛑 Servidor detenido")
        server.stop()


if __name__ == "__main__":
    main()
