/*
  servoSpeed - control how fast an SG90 servo moves

  servoSpeed(angle, speed);
    angle : where to go,    0 to 180 degrees
    speed : how fast to go, 1 (slowest) to 100 (fastest)

  Wiring:
    Brown  wire -> GND
    Red    wire -> 5V
    Orange wire -> pin 9
*/

#include <Servo.h>

const int SERVO_PIN = 9;
const int START_ANGLE = 90;   // where the servo goes when the Arduino turns on

// Pulse lengths for 0 and 180 degrees, in microseconds.
// If your servo buzzes at one end, move that number a little closer to 1500.
const int PULSE_AT_0 = 544;
const int PULSE_AT_180 = 2400;

// Degrees per second at speed 100. Speed 50 is half of this, and so on.
const float TOP_SPEED = 400.0;

Servo myServo;
float currentAngle = START_ANGLE;   // the servo can't tell us, so we remember it

void setup() {
  myServo.attach(SERVO_PIN, PULSE_AT_0, PULSE_AT_180);
  moveServoTo(START_ANGLE);
  delay(1000);
}

void loop() {
  servoSpeed(180, 10);   // go to 180 degrees slowly
  delay(1000);

  servoSpeed(0, 100);    // go back to 0 degrees at full speed
  delay(1000);

  servoSpeed(90, 30);    // go to the middle at a medium speed
  delay(1000);
}

// Moves the servo to an angle (0-180) at a speed (1-100).
// The next line of your sketch runs once the move has finished.
void servoSpeed(int angle, int speed) {
  angle = constrain(angle, 0, 180);
  speed = constrain(speed, 1, 100);

  float startAngle = currentAngle;
  float distance = angle - startAngle;
  float degreesPerSecond = TOP_SPEED * speed / 100.0;
  unsigned long moveTime = fabs(distance) / degreesPerSecond * 1000.0;

  unsigned long startTime = millis();
  unsigned long elapsed = 0;
  while (elapsed < moveTime) {
    moveServoTo(startAngle + distance * elapsed / moveTime);
    delay(10);
    elapsed = millis() - startTime;
  }

  moveServoTo(angle);   // finish exactly on the target
}

// Sends the servo straight to an angle. Used by servoSpeed().
void moveServoTo(float angle) {
  myServo.writeMicroseconds(PULSE_AT_0 + (PULSE_AT_180 - PULSE_AT_0) * angle / 180.0);
  currentAngle = angle;
}
