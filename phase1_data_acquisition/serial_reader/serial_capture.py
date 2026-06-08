#!/usr/bin/env python3
"""
Magic Wand — Serial Capture Script (VERBOSE MODE)
Fase 1: Captura datos del ESP32-C6 vía Serial y los guarda como CSV.

Uso:
    python serial_capture.py --port /dev/ttyACM0 --gesture circle
    python serial_capture.py --port /dev/ttyACM0 --gesture circle --keyboard
    python serial_capture.py --port /dev/ttyACM0 --gesture circle --samples 50
    python serial_capture.py --stats
    python serial_capture.py --monitor         # Solo ver qué llega del serial

Modos de disparo:
    Botón físico (GPIO9 en ESP32-C6): modo por defecto
    Teclado (--keyboard): presiona ESPACIO para iniciar/detener gesto
    Monitor (--monitor): solo muestra datos raw sin guardar
"""

import serial
import serial.tools.list_ports
import argparse
import os
import sys
import time
import threading
import termios
import tty
import select
from datetime import datetime

# ── Cabeceras del CSV ──
CSV_HEADER = "timestamp_ms,ax,ay,az,gx,gy,gz,roll,pitch,yaw,ax_f,ay_f,az_f"

# ── Gestos válidos ──
VALID_GESTURES = [
    "circle",
    "square",
    "zap",
    "left_right",
    "up_down",
    "zigzag",
    "spiral",
    "idle",
    "triangle",
    "cross",
    "check",
    "push",
    "pull",
    "slash_forward",
    "slash_backward"
]

# ── Colores ANSI ──
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    CYAN    = "\033[96m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    DIM     = "\033[2m"

def banner():
    print(f"""
{C.MAGENTA}{C.BOLD}╔══════════════════════════════════════════════╗
║   🪄  Magic Wand — Captura de Datos IMU      ║
║       ESP32-C6 + MPU6050  @  100 Hz          ║
╚══════════════════════════════════════════════╝{C.RESET}
""")

def list_serial_ports():
    """Lista todos los puertos seriales disponibles."""
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print(f"{C.YELLOW}⚠  No se detectaron puertos seriales.{C.RESET}")
        return
    print(f"\n{C.CYAN}Puertos seriales disponibles:{C.RESET}")
    for p in ports:
        print(f"   {C.GREEN}•{C.RESET} {p.device:15s}  {C.DIM}{p.description}{C.RESET}")
    print()

def get_next_sample_number(folder: str) -> int:
    """Encuentra el siguiente número de muestra disponible."""
    if not os.path.exists(folder):
        return 1
    files = [f for f in os.listdir(folder) if f.startswith("sample_") and f.endswith(".csv")]
    if not files:
        return 1
    nums = []
    for f in files:
        try:
            n = int(f.replace("sample_", "").replace(".csv", ""))
            nums.append(n)
        except ValueError:
            pass
    return max(nums) + 1 if nums else 1

def parse_imu_line(line: str):
    """Parsea una línea CSV del IMU y devuelve dict con valores."""
    parts = line.split(',')
    if len(parts) != 13:
        return None
    try:
        keys = ["ts","ax","ay","az","gx","gy","gz","roll","pitch","yaw","ax_f","ay_f","az_f"]
        return {k: float(v) for k, v in zip(keys, parts)}
    except ValueError:
        return None

def _progress_bar(current: int, total: int, width: int = 20) -> str:
    """Barra de progreso ASCII."""
    filled = int(width * current / total)
    bar = "█" * filled + "░" * (width - filled)
    pct = current / total * 100
    return f"{C.GREEN}[{bar}]{C.RESET} {pct:.0f}%"

# ─────────────────────────────────────────────────────────────
# MODO MONITOR — solo ver qué llega del serial
# ─────────────────────────────────────────────────────────────
def monitor_serial(port: str, baud: int):
    """Muestra en crudo TODO lo que llega del serial. Útil para debug."""
    banner()
    print(f"{C.CYAN}🔍 MODO MONITOR — {port} @ {baud} baud{C.RESET}")
    print(f"{C.DIM}Mostrando todo lo que llega del ESP32. Ctrl+C para salir.{C.RESET}\n")
    print(f"{'─'*60}")

    try:
        ser = serial.Serial(port, baud, timeout=1)
        time.sleep(0.5)
        ser.reset_input_buffer()
        print(f"{C.GREEN}✅ Conectado a {port}{C.RESET}\n")
    except serial.SerialException as e:
        print(f"{C.RED}❌ Error: {e}{C.RESET}")
        list_serial_ports()
        sys.exit(1)

    line_count = 0
    try:
        while True:
            raw = ser.readline()
            if not raw:
                print(f"\r{C.DIM}⏳ Sin datos... (¿ESP32 encendido? ¿baudrate correcto?){C.RESET}    ", end='', flush=True)
                continue

            line = raw.decode('utf-8', errors='ignore').strip()
            if not line:
                continue

            line_count += 1
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]

            if line.startswith("#"):
                print(f"\n{C.CYAN}[{ts}] {line}{C.RESET}")
            else:
                imu = parse_imu_line(line)
                if imu:
                    accel_mag = (imu['ax']**2 + imu['ay']**2 + imu['az']**2)**0.5
                    gyro_mag  = (imu['gx']**2 + imu['gy']**2 + imu['gz']**2)**0.5
                    print(
                        f"\r{C.DIM}#{line_count:4d}{C.RESET} "
                        f"[{ts}]  "
                        f"a=[{imu['ax']:+.2f},{imu['ay']:+.2f},{imu['az']:+.2f}]  "
                        f"g=[{imu['gx']:+.1f},{imu['gy']:+.1f},{imu['gz']:+.1f}]  "
                        f"|a|={C.YELLOW}{accel_mag:.2f}{C.RESET}  "
                        f"|ω|={C.MAGENTA}{gyro_mag:.1f}{C.RESET}   ",
                        end='', flush=True
                    )
                else:
                    print(f"\r{C.DIM}#{line_count:4d} RAW: {line[:70]}{C.RESET}   ", end='', flush=True)

    except KeyboardInterrupt:
        print(f"\n\n{C.YELLOW}🛑 Monitor detenido.{C.RESET}")
    finally:
        ser.close()

# ─────────────────────────────────────────────────────────────
# HELPERS PARA MODO TECLADO
# ─────────────────────────────────────────────────────────────
def _kbhit():
    """Devuelve True si hay una tecla disponible para leer (no bloqueante)."""
    return select.select([sys.stdin], [], [], 0)[0] != []

def _getkey():
    """Lee un carácter del teclado sin bloquear."""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return ch

# ─────────────────────────────────────────────────────────────
# CAPTURA PRINCIPAL
# ─────────────────────────────────────────────────────────────
def capture_gesture(port: str, baud: int, gesture: str,
                    target_samples: int, output_dir: str,
                    keyboard_mode: bool = False):
    """Captura muestras de gestos del serial y las guarda como CSV."""

    gesture_dir = os.path.join(output_dir, gesture)
    os.makedirs(gesture_dir, exist_ok=True)

    banner()
    print(f"  {C.CYAN}Puerto  :{C.RESET}  {port} @ {baud} baud")
    print(f"  {C.CYAN}Gesto   :{C.RESET}  {C.BOLD}{gesture}{C.RESET}")
    print(f"  {C.CYAN}Objetivo:{C.RESET}  {target_samples} muestras")
    print(f"  {C.CYAN}Carpeta :{C.RESET}  {gesture_dir}")

    if keyboard_mode:
        print(f"  {C.YELLOW}Modo    :  TECLADO (ESPACIO = iniciar/detener){C.RESET}")
    else:
        print(f"  {C.CYAN}Modo    :{C.RESET}  Botón físico (GPIO9 del ESP32-C6)")
    print()

    # ── Conectar ──
    try:
        ser = serial.Serial(port, baud, timeout=0.1)
        time.sleep(0.5)
        ser.reset_input_buffer()
        print(f"{C.GREEN}✅ Conectado a {port}{C.RESET}\n")
    except serial.SerialException as e:
        print(f"{C.RED}❌ Error al conectar: {e}{C.RESET}")
        list_serial_ports()
        sys.exit(1)

    print(f"{C.YELLOW}{'─'*55}{C.RESET}")
    if keyboard_mode:
        print(f"{C.BOLD}📋 Modo Teclado:{C.RESET}")
        print(f"   • Presiona {C.GREEN}{C.BOLD}[ESPACIO]{C.RESET} para {C.GREEN}INICIAR{C.RESET} el gesto")
        print(f"   • Presiona {C.RED}{C.BOLD}[ESPACIO]{C.RESET} de nuevo para {C.RED}DETENER{C.RESET}")
        print(f"   • El ESP32 enviará datos continuamente — el script")
        print(f"     captura solo el fragmento entre tus dos pulsaciones")
        print(f"   • Presiona {C.BOLD}[Q]{C.RESET} o {C.BOLD}Ctrl+C{C.RESET} para salir")
    else:
        print(f"{C.BOLD}📋 Instrucciones:{C.RESET}")
        print(f"   1. Presiona el {C.CYAN}BOOT button (GPIO9){C.RESET} del ESP32-C6 para {C.GREEN}INICIAR{C.RESET}")
        print(f"   2. Realiza el movimiento: {C.MAGENTA}{C.BOLD}{gesture}{C.RESET}")
        print(f"   3. Suelta el botón para {C.RED}DETENER{C.RESET}")
        print(f"   4. Repite hasta llegar a {target_samples} muestras")
        print(f"   5. Presiona {C.BOLD}Ctrl+C{C.RESET} para salir")
        print(f"\n{C.DIM}   Tip: si el botón no responde, usa --keyboard{C.RESET}")
    print(f"{C.YELLOW}{'─'*55}{C.RESET}\n")

    print(f"{C.DIM}[RAW] Mostrando todo lo que llega del ESP32...{C.RESET}\n")

    sample_count = 0
    in_gesture   = False
    rows         = []
    sample_num   = 1
    line_count   = 0

    # Estado del teclado compartido entre threads
    kb_state = {"toggle": False, "quit": False}

    def _kb_listener():
        """Hilo que escucha el teclado en modo keyboard."""
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while not kb_state["quit"]:
                if select.select([sys.stdin], [], [], 0.05)[0]:
                    ch = sys.stdin.read(1)
                    if ch in (' ', '\r', '\n'):
                        kb_state["toggle"] = True
                    elif ch.lower() == 'q' or ch == '\x03':  # q o Ctrl+C
                        kb_state["quit"] = True
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    if keyboard_mode:
        kb_thread = threading.Thread(target=_kb_listener, daemon=True)
        kb_thread.start()
        print(f"{C.YELLOW}⌨  Listo. Presiona [ESPACIO] para iniciar el primer gesto...{C.RESET}\n")

    # ─────────────────────────────────────────────
    # Función interna para iniciar/detener gesto en modo teclado
    # (envía comandos al ESP32 por serial para compatibilidad)
    # ─────────────────────────────────────────────
    def _kb_start_gesture():
        nonlocal in_gesture, rows, line_count, sample_num
        in_gesture = True
        rows       = []
        line_count = 0
        sample_num = get_next_sample_number(gesture_dir)
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n{C.GREEN}{C.BOLD}▶  [{ts}] GESTO INICIADO (teclado) — muestra #{sample_num}{C.RESET}")
        print(f"   {C.DIM}Realiza el gesto '{gesture}' y presiona [ESPACIO] para detener...{C.RESET}")

    def _kb_stop_gesture():
        nonlocal in_gesture, sample_count
        in_gesture = False
        _save_or_discard(rows, line_count, sample_num, gesture_dir)
        sample_count_local = sample_count
        return sample_count_local

    def _save_or_discard(rows_data, lc, snum, gdir):
        nonlocal sample_count
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        duration_ms = lc * 10
        if lc >= 10:
            filepath = os.path.join(gdir, f"sample_{snum}.csv")
            with open(filepath, 'w') as f:
                f.write(CSV_HEADER + "\n")
                for row in rows_data:
                    f.write(row + "\n")
            sample_count += 1
            print(f"\n{C.GREEN}{C.BOLD}■  [{ts}] GESTO GUARDADO{C.RESET}")
            print(f"   Duración : {duration_ms} ms  ({lc} muestras)")
            print(f"   Archivo  : {C.CYAN}sample_{snum}.csv{C.RESET}")
            print(f"   Progreso : {C.BOLD}{sample_count}/{target_samples}{C.RESET}  {_progress_bar(sample_count, target_samples)}")
        else:
            print(f"\n{C.YELLOW}⚠  [{ts}] GESTO DEMASIADO CORTO — descartado ({lc} muestras, min 10){C.RESET}")

        print(f"\n{C.DIM}{'─'*55}{C.RESET}")
        if sample_count < target_samples:
            remaining = target_samples - sample_count
            if keyboard_mode:
                print(f"{C.DIM}Presiona [ESPACIO] para el siguiente gesto. ({remaining} restantes){C.RESET}\n")
            else:
                print(f"{C.DIM}Esperando el siguiente gesto... ({remaining} restantes){C.RESET}\n")

    try:
        while sample_count < target_samples:
            # ── Procesar evento de teclado ──
            if keyboard_mode and kb_state["toggle"]:
                kb_state["toggle"] = False
                if not in_gesture:
                    _kb_start_gesture()
                else:
                    _kb_stop_gesture()
                    if kb_state["quit"]:
                        break
                    continue

            if keyboard_mode and kb_state["quit"]:
                break

            # ── Leer línea del serial ──
            try:
                raw = ser.readline()
                if not raw:
                    if not in_gesture and not keyboard_mode:
                        print(f"\r{C.DIM}⏳ Sin datos... ¿ESP32 encendido? ¿baudrate correcto?{C.RESET}    ", end='', flush=True)
                    continue
                line = raw.decode('utf-8', errors='ignore').strip()
            except serial.SerialException as e:
                print(f"\n{C.RED}❌ Error de serial: {e}{C.RESET}")
                break

            if not line:
                continue

            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]

            # ── Interpretar línea ──
            if line == "#START_GESTURE":
                # Disparado por botón físico del ESP32
                in_gesture  = True
                rows        = []
                line_count  = 0
                sample_num  = get_next_sample_number(gesture_dir)
                print(f"\n{C.GREEN}{C.BOLD}▶  [{ts}] GESTO INICIADO (botón) — muestra #{sample_num}{C.RESET}")
                print(f"   {C.DIM}Realiza el gesto...{C.RESET}")

            elif line == "#END_GESTURE":
                # Fin disparado por botón físico
                in_gesture = False
                _save_or_discard(rows, line_count, sample_num, gesture_dir)

            elif line.startswith("#"):
                # Mensajes del firmware
                print(f"\n{C.CYAN}[{ts}] {line}{C.RESET}")

            else:
                # ── Línea de datos IMU ──
                if in_gesture or keyboard_mode:
                    rows.append(line)
                    line_count += 1

                imu = parse_imu_line(line)
                if imu:
                    accel_mag = (imu['ax']**2 + imu['ay']**2 + imu['az']**2)**0.5
                    gyro_mag  = (imu['gx']**2 + imu['gy']**2 + imu['gz']**2)**0.5
                    capturing_indicator = f"{C.GREEN}●{C.RESET}" if in_gesture else f"{C.DIM}○{C.RESET}"
                    print(
                        f"\r  {capturing_indicator} {C.BLUE}#{line_count if in_gesture else '-':3}{C.RESET} "
                        f"ts={C.DIM}{imu['ts']:.0f}ms{C.RESET}  "
                        f"a=[{imu['ax']:+.2f},{imu['ay']:+.2f},{imu['az']:+.2f}]g  "
                        f"g=[{imu['gx']:+.1f},{imu['gy']:+.1f},{imu['gz']:+.1f}]°/s  "
                        f"|a|={C.YELLOW}{accel_mag:.2f}{C.RESET}  "
                        f"|ω|={C.MAGENTA}{gyro_mag:.1f}{C.RESET}   ",
                        end='', flush=True
                    )
                else:
                    print(f"\r{C.DIM}[raw] {line[:70]}{C.RESET}   ", end='', flush=True)

    except KeyboardInterrupt:
        print(f"\n\n{C.YELLOW}🛑 Captura detenida por el usuario{C.RESET}")
    finally:
        if keyboard_mode:
            kb_state["quit"] = True
        ser.close()
        print(f"{C.DIM}Puerto {port} cerrado.{C.RESET}")

    print(f"\n{C.GREEN}{C.BOLD}✨ Captura completada: {sample_count} de {target_samples} muestras guardadas{C.RESET}")
    print(f"   Carpeta: {gesture_dir}\n")
    return sample_count


def list_stats(output_dir: str):
    """Muestra estadísticas de muestras capturadas por gesto."""
    print(f"\n{C.CYAN}{C.BOLD}📊 Estadísticas del Dataset:{C.RESET}")
    print(f"   {'Gesto':<15} {'Muestras':>8}  {'Progreso'}")
    print("   " + "─"*50)
    total = 0
    for gesture in VALID_GESTURES:
        gesture_dir = os.path.join(output_dir, gesture)
        if os.path.exists(gesture_dir):
            n = len([f for f in os.listdir(gesture_dir) if f.endswith(".csv")])
            total += n
            if n >= 1000:
                status = f"{C.GREEN}✅ suficiente{C.RESET}"
            elif n >= 500:
                status = f"{C.YELLOW}⚠️  aceptable{C.RESET}"
            else:
                status = f"{C.RED}❌ insuficiente{C.RESET}"
            bar = _progress_bar(min(n, 1000), 1000, width=10)
            print(f"   {gesture:<15} {n:>6} muestras  {bar}  {status}")
        else:
            print(f"   {C.DIM}{gesture:<15}      0 muestras  {_progress_bar(0,1000,10)}  {C.RED}❌ sin datos{C.RESET}")
    print(f"\n   {C.BOLD}Total: {total} muestras{C.RESET}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Magic Wand — Captura de datos ESP32-C6 + MPU6050',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Ejemplos:
  python serial_capture.py --port /dev/ttyACM0 --gesture circle
  python serial_capture.py --port /dev/ttyACM0 --gesture circle --keyboard
  python serial_capture.py --port /dev/ttyACM0 --gesture square --samples 30
  python serial_capture.py --monitor
  python serial_capture.py --stats
  python serial_capture.py --list-ports
        """
    )
    parser.add_argument('--port', type=str, default='/dev/ttyACM0',
                        help='Puerto serial (default: /dev/ttyACM0)')
    parser.add_argument('--baud', type=int, default=115200,
                        help='Velocidad de comunicación (default: 115200)')
    parser.add_argument('--gesture', type=str, choices=VALID_GESTURES,
                        help='Tipo de gesto a capturar')
    parser.add_argument('--samples', type=int, default=1000,
                        help='Número de muestras a capturar (default: 1000)')
    parser.add_argument('--output', type=str,
                        default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             '..', '..', 'phase2_dataset', 'raw_data'),
                        help='Directorio de salida')
    parser.add_argument('--keyboard', action='store_true',
                        help='Usar ESPACIO para iniciar/detener (sin botón físico)')
    parser.add_argument('--monitor', action='store_true',
                        help='Solo monitorear datos raw del serial (sin guardar)')
    parser.add_argument('--stats', action='store_true',
                        help='Mostrar estadísticas del dataset actual')
    parser.add_argument('--list-ports', action='store_true',
                        help='Listar puertos seriales disponibles')

    args = parser.parse_args()
    output_dir = os.path.abspath(args.output)

    if args.list_ports:
        list_serial_ports()
        return

    if args.stats:
        list_stats(output_dir)
        return

    if args.monitor:
        monitor_serial(args.port, args.baud)
        return

    if not args.gesture:
        banner()
        print(f"{C.RED}❌ Debes especificar el gesto con --gesture{C.RESET}")
        print(f"   Gestos disponibles: {C.CYAN}{', '.join(VALID_GESTURES)}{C.RESET}")
        print(f"\n   Ejemplos:")
        print(f"   {C.DIM}python serial_capture.py --port /dev/ttyACM0 --gesture circle{C.RESET}")
        print(f"   {C.DIM}python serial_capture.py --port /dev/ttyACM0 --gesture circle --keyboard{C.RESET}")
        print(f"   {C.DIM}python serial_capture.py --monitor   (ver qué llega del serial){C.RESET}\n")
        list_serial_ports()
        sys.exit(1)

    capture_gesture(args.port, args.baud, args.gesture, args.samples, output_dir,
                    keyboard_mode=args.keyboard)
    list_stats(output_dir)


if __name__ == "__main__":
    main()
