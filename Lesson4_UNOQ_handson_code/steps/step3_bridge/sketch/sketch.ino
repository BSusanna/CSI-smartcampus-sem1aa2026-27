// Step 3 - Bridge: Python sends a number, the MCU shows it on the matrix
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

void setup() {
  matrix.begin();
  matrix.setGrayscaleBits(1);
  Bridge.begin();
  Monitor.begin();
  Bridge.provide_safe("show_number", show_number);   // Python can now call "show_number"
  show_number(0);
}

void loop() {
}
