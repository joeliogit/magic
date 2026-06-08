// ============================================================
// Magic Wand — Comandos IR por dispositivo
// Agregar aquí los códigos de tus aparatos específicos.
// Usar IRScanner para capturar los códigos de tus controles.
// ============================================================
#pragma once

// ─────────────────────────────────────────────────────────────
// TELEVISOR (Ejemplo: Samsung — protocolo NEC)
// Reemplaza con los valores de tu TV usando IRScanner
// ─────────────────────────────────────────────────────────────
#define IR_TV_POWER    0xE0E040BF  // Power Toggle
#define IR_TV_VOL_UP   0xE0E0E01F  // Volumen +
#define IR_TV_VOL_DOWN 0xE0E0D02F  // Volumen -
#define IR_TV_MUTE     0xE0E0F00F  // Silencio
#define IR_TV_CH_UP    0xE0E048B7  // Canal +
#define IR_TV_CH_DOWN  0xE0E008F7  // Canal -
#define IR_TV_INPUT    0xE0E0807F  // Fuente/Input
#define IR_TV_HOME     0xE0E09E61  // Home/Menu

// ─────────────────────────────────────────────────────────────
// AIRE ACONDICIONADO (LG, protocolo NEC)
// Los A/C suelen usar tramas RAW, no NEC simple
// Capturar con: https://github.com/crankyoldgit/IRremoteESP8266/wiki
// ─────────────────────────────────────────────────────────────

// Comando RAW de ejemplo (capturar con receptor IR tu A/C real)
// Estos valores son PLACEHOLDER — debes reemplazarlos
const uint16_t AC_POWER_ON_RAW[] = {
  3248, 3269, 812, 812, 812, 2474, 812, 812, 812, 2474,
  812, 2474, 812, 2474, 812, 2474, 812, 812, 812, 2474,
  812, 812, 812, 812, 812, 812, 812, 812, 812, 812,
  812, 812, 812, 812, 812, 812, 812, 2474, 812, 812,
  812, 2474, 812, 2474, 812, 812, 812, 2474, 812, 2474,
  812, 2474, 812, 812, 812, 2474, 812, 2474, 812, 812,
  812, 2474, 812, 812, 812, 812, 812, 2474, 812
};
const int AC_RAW_LEN = sizeof(AC_POWER_ON_RAW) / sizeof(AC_POWER_ON_RAW[0]);

const uint16_t AC_TEMP_UP_RAW[] = {
  // Placeholder — capturar de tu control real
  3248, 3269, 812, 812, 812, 2474, 812, 2474
};
const int AC_TEMP_UP_RAW_LEN = sizeof(AC_TEMP_UP_RAW) / sizeof(AC_TEMP_UP_RAW[0]);

// ─────────────────────────────────────────────────────────────
// PROYECTOR (Ejemplo: Epson — protocolo NEC)
// ─────────────────────────────────────────────────────────────
#define IR_PROJ_POWER  0x00FF609F
#define IR_PROJ_BLANK  0x00FF3CC3

// ─────────────────────────────────────────────────────────────
// EQUIPO DE AUDIO (Sony, protocolo SONY)
// ─────────────────────────────────────────────────────────────
#define IR_AUDIO_POWER   0xA90   // Sony 12-bit
#define IR_AUDIO_VOL_UP  0x490
#define IR_AUDIO_VOL_DN  0xC90

// ─────────────────────────────────────────────────────────────
// RECEPTOR IR (para capturar tus propios códigos)
// Conectar: GPIO 35 → Data del receptor IR
// Usar el ejemplo IRrecvDump del IRremoteESP8266 para capturar
// ─────────────────────────────────────────────────────────────
#define IR_RX_PIN  35

/*
 * ═══════════════════════════════════════════════════════════
 * INSTRUCCIONES PARA CAPTURAR TUS PROPIOS CÓDIGOS IR:
 * ═══════════════════════════════════════════════════════════
 * 
 * 1. Conecta un receptor IR TSOP38238 al GPIO 35
 * 2. Carga el sketch: File > Examples > IRremoteESP8266 > IRrecvDump
 * 3. Apunta tu control al receptor y presiona cada botón
 * 4. Copia los códigos al Serial Monitor
 * 5. Pega los valores en este archivo
 * 
 * Libería: https://github.com/crankyoldgit/IRremoteESP8266
 */
