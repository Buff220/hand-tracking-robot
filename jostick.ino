#include <Servo.h>

// -----------------------
// Servo Objects
// -----------------------
Servo servoLeft;   // Left wheel
Servo servoRight;  // Right wheel

// -----------------------
// Pins
// -----------------------
const int SERVO_LEFT_PIN  = 3;
const int SERVO_RIGHT_PIN = 5;

const int VRx_PIN = A0;  // joystick X-axis (left/right)
const int VRy_PIN = A1;  // joystick Y-axis (forward/back)

// -----------------------
// Continuous Servo Values
// -----------------------
const int STOP_PULSE  = 1500;  // neutral (stop)
const int FORWARD_PULSE = 2000;  // adjust speed
const int BACKWARD_PULSE = 1000; // adjust speed

const int DEADZONE = 100;  // analog deadzone around center (512)

// -----------------------
void setup() {
  servoLeft.attach(SERVO_LEFT_PIN);
  servoRight.attach(SERVO_RIGHT_PIN);

  servoLeft.writeMicroseconds(STOP_PULSE);
  servoRight.writeMicroseconds(STOP_PULSE);

  Serial.begin(115200);
  Serial.println("Joystick car ready!");
}

void loop() {
  int x = analogRead(VRx_PIN);  // 0-1023
  int y = analogRead(VRy_PIN);  // 0-1023

  // Map to direction with deadzone
  int xOffset = x - 512;  // -512 .. 511
  int yOffset = y - 512;  // -512 .. 511

  // Stop if both axes in deadzone
  if (abs(xOffset) < DEADZONE && abs(yOffset) < DEADZONE) {
    servoLeft.writeMicroseconds(STOP_PULSE);
    servoRight.writeMicroseconds(STOP_PULSE);
    return;
  }

  // Forward / Backward priority
  if (abs(yOffset) >= DEADZONE) {
    if (yOffset > 0) {  // forward
      servoLeft.writeMicroseconds(FORWARD_PULSE);
      servoRight.writeMicroseconds(FORWARD_PULSE);
      Serial.println("Moving FORWARD");
    } else {  // backward
      servoLeft.writeMicroseconds(BACKWARD_PULSE);
      servoRight.writeMicroseconds(BACKWARD_PULSE);
      Serial.println("Moving BACKWARD");
    }
  } 
  // Rotate left/right
  else if (abs(xOffset) >= DEADZONE) {
    if (xOffset >0) {  // rotate right
      servoLeft.writeMicroseconds(FORWARD_PULSE);
      servoRight.writeMicroseconds(BACKWARD_PULSE);
      Serial.println("Rotating RIGHT");
    } else {  // rotate left
      servoLeft.writeMicroseconds(BACKWARD_PULSE);
      servoRight.writeMicroseconds(FORWARD_PULSE);
      Serial.println("Rotating LEFT");
    }
  }

  delay(20); // small delay for stability
}