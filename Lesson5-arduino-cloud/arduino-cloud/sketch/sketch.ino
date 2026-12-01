/*
 * Arduino UNO Q - Cloud Dashboard with LED Matrix
 * MCU side (STM32U585 @ Zephyr OS)
 *
 * Features:
 * - Scrolls text on the 8x13 LED matrix
 * - Controls RGB LEDs 3 and 4 via Bridge RPC
 *
 * Aligned with Lesson 4:
 * - console output with Monitor (Serial does not reach the App Lab console)
 * - RGB LEDs 3 and 4 are both active-low (LOW / 0 = on)
 * - functions that touch the hardware or the shared state use Bridge.provide_safe
 */

#include <Arduino_LED_Matrix.h>
#include <Arduino_RouterBridge.h>

#ifndef LED3_R
  #define LED3_R PH10
  #define LED3_G PH11
  #define LED3_B PH12
#endif

#ifndef LED4_R
  #define LED4_R PH13
  #define LED4_G PH14
  #define LED4_B PH15
#endif

enum DisplayMode {
  MODE_MESSAGE,
  MODE_OFF
};

Arduino_LED_Matrix matrix;
DisplayMode currentMode = MODE_OFF;
String currentMsg = "UNO Q READY";
unsigned long eventCount = 0;
unsigned long lastHeartbeat = 0;
int scrollOffset = 0;
unsigned long lastScrollMs = 0;

static const int MATRIX_W = 13;
static const int MATRIX_H = 8;
static const int FONT_W = 5;
static const int FONT_H = 7;
static const int CHAR_SPACING = 1;
static const unsigned long SCROLL_INTERVAL_MS = 80;

struct Glyph {
  char ch;
  uint8_t cols[FONT_W];
};

static const Glyph FONT[] = {
  {' ', {0x00, 0x00, 0x00, 0x00, 0x00}},
  {'0', {0x3E, 0x51, 0x49, 0x45, 0x3E}},
  {'1', {0x00, 0x42, 0x7F, 0x40, 0x00}},
  {'2', {0x62, 0x51, 0x49, 0x49, 0x46}},
  {'3', {0x22, 0x49, 0x49, 0x49, 0x36}},
  {'4', {0x18, 0x14, 0x12, 0x7F, 0x10}},
  {'5', {0x2F, 0x49, 0x49, 0x49, 0x31}},
  {'6', {0x3E, 0x49, 0x49, 0x49, 0x32}},
  {'7', {0x01, 0x71, 0x09, 0x05, 0x03}},
  {'8', {0x36, 0x49, 0x49, 0x49, 0x36}},
  {'9', {0x26, 0x49, 0x49, 0x49, 0x3E}},
  {'A', {0x7E, 0x11, 0x11, 0x11, 0x7E}},
  {'B', {0x7F, 0x49, 0x49, 0x49, 0x36}},
  {'C', {0x3E, 0x41, 0x41, 0x41, 0x22}},
  {'D', {0x7F, 0x41, 0x41, 0x22, 0x1C}},
  {'E', {0x7F, 0x49, 0x49, 0x49, 0x41}},
  {'F', {0x7F, 0x09, 0x09, 0x09, 0x01}},
  {'G', {0x3E, 0x41, 0x49, 0x49, 0x7A}},
  {'H', {0x7F, 0x08, 0x08, 0x08, 0x7F}},
  {'I', {0x00, 0x41, 0x7F, 0x41, 0x00}},
  {'J', {0x20, 0x40, 0x41, 0x3F, 0x01}},
  {'K', {0x7F, 0x08, 0x14, 0x22, 0x41}},
  {'L', {0x7F, 0x40, 0x40, 0x40, 0x40}},
  {'M', {0x7F, 0x02, 0x0C, 0x02, 0x7F}},
  {'N', {0x7F, 0x04, 0x08, 0x10, 0x7F}},
  {'O', {0x3E, 0x41, 0x41, 0x41, 0x3E}},
  {'P', {0x7F, 0x09, 0x09, 0x09, 0x06}},
  {'Q', {0x3E, 0x41, 0x51, 0x21, 0x5E}},
  {'R', {0x7F, 0x09, 0x19, 0x29, 0x46}},
  {'S', {0x46, 0x49, 0x49, 0x49, 0x31}},
  {'T', {0x01, 0x01, 0x7F, 0x01, 0x01}},
  {'U', {0x3F, 0x40, 0x40, 0x40, 0x3F}},
  {'V', {0x1F, 0x20, 0x40, 0x20, 0x1F}},
  {'W', {0x7F, 0x20, 0x18, 0x20, 0x7F}},
  {'X', {0x63, 0x14, 0x08, 0x14, 0x63}},
  {'Y', {0x03, 0x04, 0x78, 0x04, 0x03}},
  {'Z', {0x61, 0x51, 0x49, 0x45, 0x43}},
  {'.', {0x00, 0x60, 0x60, 0x00, 0x00}},
  {'-', {0x08, 0x08, 0x08, 0x08, 0x08}},
  {'!', {0x00, 0x00, 0x5F, 0x00, 0x00}},
  {':', {0x00, 0x36, 0x36, 0x00, 0x00}},
};

const Glyph* findGlyph(char c) {
  for (size_t i = 0; i < sizeof(FONT) / sizeof(FONT[0]); ++i) {
    if (FONT[i].ch == c) {
      return &FONT[i];
    }
  }
  return &FONT[0];
}

void setAllLedsPwm(int r, int g, int b) {
  r = constrain(r, 0, 255);
  g = constrain(g, 0, 255);
  b = constrain(b, 0, 255);

  // RGB LEDs 3 and 4 are both active-low: 0 = full on, 255 = off
  analogWrite(LED3_R, 255 - r);
  analogWrite(LED3_G, 255 - g);
  analogWrite(LED3_B, 255 - b);

  analogWrite(LED4_R, 255 - r);
  analogWrite(LED4_G, 255 - g);
  analogWrite(LED4_B, 255 - b);
}

void clearMatrix() {
  matrix.clear();
}

void renderMessageFrame(const String& msg, int offset) {
  uint8_t frame[MATRIX_W * MATRIX_H];
  for (int i = 0; i < MATRIX_W * MATRIX_H; ++i) {
    frame[i] = 0;
  }

  const int textWidth = msg.length() * (FONT_W + CHAR_SPACING);

  for (int x = 0; x < MATRIX_W; ++x) {
    int globalCol = offset + x;
    if (globalCol < 0 || globalCol >= textWidth) {
      continue;
    }

    int charIndex = globalCol / (FONT_W + CHAR_SPACING);
    int colInChar = globalCol % (FONT_W + CHAR_SPACING);
    if (colInChar >= FONT_W) {
      continue;
    }

    char ch = msg.charAt(charIndex);
    const Glyph* glyph = findGlyph(ch);
    uint8_t columnBits = glyph->cols[colInChar];

    for (int y = 0; y < FONT_H; ++y) {
      if (columnBits & (1 << y)) {
        int row = y;
        int idx = row * MATRIX_W + x;
        frame[idx] = 7;
      }
    }
  }

  matrix.draw(frame);
}

void setup() {
  matrix.begin();
  matrix.setGrayscaleBits(3);
  clearMatrix();

  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);
  pinMode(LED4_R, OUTPUT);
  pinMode(LED4_G, OUTPUT);
  pinMode(LED4_B, OUTPUT);
  setAllLedsPwm(0, 0, 0);

  Bridge.begin();
  Monitor.begin();
  Monitor.println("[MCU] Bridge ready");

  Bridge.provide_safe("set_message", [](String msg) {
    msg.toUpperCase();
    currentMsg = msg;
    currentMode = MODE_MESSAGE;
    scrollOffset = -MATRIX_W;
    eventCount++;
    return true;
  });

  Bridge.provide_safe("clear_matrix", []() {
    currentMode = MODE_OFF;
    eventCount++;
    return true;
  });

  Bridge.provide_safe("set_led3_color", [](int r, int g, int b) {
    setAllLedsPwm(r, g, b);
    eventCount++;
    return true;
  });

  // read-only, no hardware: plain provide is enough
  Bridge.provide("get_status", []() {
    String json = "{\"events\":" + String(eventCount) + "}";
    return json;
  });

  Monitor.println("[MCU] Bridge providers registered");
}

void loop() {
  switch (currentMode) {
    case MODE_MESSAGE:
      if (currentMsg.length() == 0) {
        clearMatrix();
        break;
      }

      if (millis() - lastScrollMs >= SCROLL_INTERVAL_MS) {
        renderMessageFrame(currentMsg, scrollOffset);
        scrollOffset++;
        const int textWidth = currentMsg.length() * (FONT_W + CHAR_SPACING);
        if (scrollOffset > textWidth) {
          scrollOffset = -MATRIX_W;
        }
        lastScrollMs = millis();
      }
      break;

    case MODE_OFF:
      clearMatrix();
      break;
  }

  if (millis() - lastHeartbeat > 30000) {
    lastHeartbeat = millis();
    Monitor.println("[MCU] Heartbeat OK");
  }
}
