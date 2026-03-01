#include <Servo.h>

// -----------------------
// Servo Objects
// -----------------------
Servo servo1;
Servo servo2;

// -----------------------
// Pins
// -----------------------
const int SERVO1_PIN = 3;
const int SERVO2_PIN = 5;

// -----------------------
// Continuous Servo Values
// -----------------------
const int DISTANCE=100; //Higher --> more speed
const int STOP_PULSE  = 1500;  // neutral (stop)
const int RIGHT_PULSE = STOP_PULSE+DISTANCE;  // adjust if too fast
const int LEFT_PULSE  = STOP_PULSE-DISTANCE;  // adjust if too fast

void setup() {
  Serial.begin(115200);

  servo1.attach(SERVO1_PIN);
  servo2.attach(SERVO2_PIN);

  servo1.writeMicroseconds(STOP_PULSE);
  servo2.writeMicroseconds(STOP_PULSE);

  Serial.println("Ready. Send numbers 1-6.");
}

void loop() {

  if (Serial.available() > 0) {
    int command = Serial.parseInt();

    switch (command) {

      // -------- Servo 1 --------
      case 1: // move right
        servo1.writeMicroseconds(RIGHT_PULSE);
        Serial.println("Servo1 RIGHT");
        break;

      case 2: // move left
        servo1.writeMicroseconds(LEFT_PULSE);
        Serial.println("Servo1 LEFT");
        break;

      case 3: // stop
        servo1.writeMicroseconds(STOP_PULSE);
        Serial.println("Servo1 STOP");
        break;

      // -------- Servo 2 --------
      case 4: // move right
        servo2.writeMicroseconds(LEFT_PULSE);
        Serial.println("Servo2 RIGHT");
        break;

      case 5: // move left
        servo2.writeMicroseconds(RIGHT_PULSE);
        Serial.println("Servo2 LEFT");
        break;

      case 6: // stop
        servo2.writeMicroseconds(STOP_PULSE);
        Serial.println("Servo2 STOP");
        break;

      default:
        Serial.println("Unknown command");
        break;
    }
  }
}