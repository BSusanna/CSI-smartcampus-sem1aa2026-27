// Step 1 - Hello MCU: blink the green LED of RGB LED 3 and write to the App Lab console
#include <Arduino_RouterBridge.h>

void setup() {
  pinMode(LED3_G, OUTPUT);
  Bridge.begin();
  Monitor.begin();
}

void loop() {
  digitalWrite(LED3_G, LOW);     // RGB LEDs 3 and 4 are active low: LOW = on
  Monitor.println("MCU: LED on");
  delay(500);
  digitalWrite(LED3_G, HIGH);    // HIGH = off
  delay(500);
}
