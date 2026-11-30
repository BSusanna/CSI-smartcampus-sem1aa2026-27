// Smarter Campus - Lesson 4 hands-on: on-device forecast on the Arduino UNO Q
// MCU side (STM32). Receives the forecast from Python through the Bridge and shows it:
//  - LED matrix: the forecast number of people (2 digits) and a bar (0-40 people) on the bottom row
//  - RGB LED 3: green = free, blue = occupied, red = crowded
//  - RGB LED 4: red when Python reports an anomaly
// The RGB LEDs 3 and 4 are active low: LOW = on, HIGH = off.

#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>

Arduino_LED_Matrix matrix;
uint8_t frame[104];            // 8 rows x 13 columns, row by row: pixel (row, col) = frame[row * 13 + col]

// Digits 3 pixels wide and 5 pixels high: each row is 3 bits (left pixel = bit 2)
const uint8_t DIGITS[10][5] = {
  {7, 5, 5, 5, 7}, {2, 6, 2, 2, 7}, {7, 1, 7, 4, 7}, {7, 1, 7, 1, 7}, {5, 5, 7, 1, 1},
  {7, 4, 7, 1, 7}, {7, 4, 7, 5, 7}, {7, 1, 1, 1, 1}, {7, 5, 7, 5, 7}, {7, 5, 7, 1, 7}
};

void drawDigit(int d, int col0) {
  for (int r = 0; r < 5; r++)
    for (int c = 0; c < 3; c++)
      if (DIGITS[d][r] & (4 >> c)) frame[(r + 1) * 13 + col0 + c] = 1;
}

void show_number(int n) {
  n = constrain(n, 0, 99);
  memset(frame, 0, sizeof(frame));
  if (n >= 10) drawDigit(n / 10, 3);
  drawDigit(n % 10, 7);
  int bar = map(constrain(n, 0, 40), 0, 40, 0, 13);   // bottom row: how full is the room (40 seats)
  for (int c = 0; c < bar; c++) frame[7 * 13 + c] = 1;
  matrix.draw(frame);
}

void set_state(int s) {          // 0 free, 1 occupied, 2 crowded
  digitalWrite(LED3_G, s == 0 ? LOW : HIGH);
  digitalWrite(LED3_B, s == 1 ? LOW : HIGH);
  digitalWrite(LED3_R, s == 2 ? LOW : HIGH);
}

void set_alarm(bool on) {
  digitalWrite(LED4_R, on ? LOW : HIGH);
}

void setup() {
  matrix.begin();
  matrix.setGrayscaleBits(1);
  int leds[] = {LED3_R, LED3_G, LED3_B, LED4_R, LED4_G, LED4_B};
  for (int p : leds) { pinMode(p, OUTPUT); digitalWrite(p, HIGH); }   // all off

  Bridge.begin();
  Monitor.begin();
  // provide_safe: the function runs between two passes of loop(), safe for the Arduino API
  Bridge.provide_safe("show_number", show_number);
  Bridge.provide_safe("set_state", set_state);
  Bridge.provide_safe("set_alarm", set_alarm);

  show_number(0);
  Monitor.println("Sketch ready: waiting for Python");
}

void loop() {
  // nothing to do here: the work is done when Python calls. Never block loop() with long delays.
}
