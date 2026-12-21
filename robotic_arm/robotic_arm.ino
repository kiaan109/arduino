/*
  Hand-Controlled Robotic Arm (Arduino side)
  ==========================================

  This sketch drives the servos of a robotic arm with the Servo.h library.
  It does NOT look at the camera itself: an Arduino is far too small to run
  OpenCV. The Python program `hand_tracker/hand_tracker.py` runs on your
  computer, watches your hand through the iPad camera with OpenCV +
  MediaPipe, and sends servo angles to this sketch over USB serial.

      iPad camera --Wi-Fi/USB--> computer (OpenCV) --USB serial--> Arduino --> servos

  Serial protocol (115200 baud):
    <b,s,e,w,g>   Set target angles in degrees, one per servo, in the order
                  Base, Shoulder, Elbow, Wrist, Gripper.
                  Example:  <90,90,90,90,55>
    H             Move every servo back to its HOME angle.
    L             Print the angle limits (the Python program reads these).
    ?             Print the current and target angles.

  You can type these commands in the Arduino IDE Serial Monitor to test the
  arm without Python (set the baud rate to 115200).

  WIRING (see README.md for a diagram)
    - Uno USB socket -> laptop (sends the angles and powers the Uno)
    - Servo signal wires (usually orange/yellow) -> pins listed in SERVO_PINS
    - Servo power (red) -> SMPS +V, 5-6 V (NOT the Uno's 5V pin)
    - Servo ground (brown/black) -> SMPS -V/COM AND an Uno GND pin
*/

#include <Servo.h>

// ---------------------------------------------------------------------------
// Settings: change these to match your arm
// ---------------------------------------------------------------------------

const uint8_t NUM_SERVOS = 5;

// Order:                                 Base  Shoulder  Elbow  Wrist  Gripper
const uint8_t SERVO_PINS[NUM_SERVOS]   = {   3,        5,     6,     9,     10 };

// Safe angle range for each joint. Start narrow and widen it carefully:
// a servo pushing against a mechanical stop gets hot and can burn out.
const int MIN_ANGLE[NUM_SERVOS]        = {  10,       30,    30,     0,     20 };
const int MAX_ANGLE[NUM_SERVOS]        = { 170,      150,   150,   180,     90 };

// Where each joint goes at power-up and on the H command.
const int HOME_ANGLE[NUM_SERVOS]       = {  90,       90,    90,    90,     55 };

// Top speed of each joint in degrees per second. Lower = smoother and gentler.
const float MAX_SPEED[NUM_SERVOS]      = { 120,       90,    90,   180,    250 };

// Pulse widths that equal 0 and 180 degrees. 544-2400 is the Servo.h default.
// Many SG90 / MG90S / MG996R servos use about 500-2500.
const int SERVO_MIN_US = 544;
const int SERVO_MAX_US = 2400;

const long BAUD_RATE = 115200;
const unsigned long UPDATE_INTERVAL_MS = 10;   // servo update rate (100 Hz)

// ---------------------------------------------------------------------------

const char* const JOINT_NAMES[NUM_SERVOS] = { "Base", "Shoulder", "Elbow", "Wrist", "Gripper" };

Servo servos[NUM_SERVOS];
float currentAngle[NUM_SERVOS];   // where each servo is now (moves smoothly)
float targetAngle[NUM_SERVOS];    // where each servo is heading

char packet[48];                  // text between '<' and '>'
uint8_t packetLength = 0;
bool readingPacket = false;

unsigned long lastUpdateMs = 0;

int clampAngle(uint8_t i, long angle) {
  if (angle < MIN_ANGLE[i]) return MIN_ANGLE[i];
  if (angle > MAX_ANGLE[i]) return MAX_ANGLE[i];
  return (int)angle;
}

int angleToMicros(float angle) {
  return (int)(SERVO_MIN_US + angle * (SERVO_MAX_US - SERVO_MIN_US) / 180.0 + 0.5);
}

void goHome() {
  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    targetAngle[i] = clampAngle(i, HOME_ANGLE[i]);
  }
}

void printLimits() {
  // Format: LIMITS min:max,min:max,...   (read by hand_tracker.py)
  Serial.print(F("LIMITS "));
  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    if (i > 0) Serial.print(',');
    Serial.print(MIN_ANGLE[i]);
    Serial.print(':');
    Serial.print(MAX_ANGLE[i]);
  }
  Serial.println();
}

void printStatus() {
  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    Serial.print(JOINT_NAMES[i]);
    Serial.print(F(": now "));
    Serial.print((int)(currentAngle[i] + 0.5));
    Serial.print(F(", target "));
    Serial.println((int)(targetAngle[i] + 0.5));
  }
}

// Turns "90,45,120,90,30" into five target angles.
// Ignores the whole packet if anything in it is wrong.
void handlePacket(char* text) {
  long values[NUM_SERVOS];
  uint8_t count = 0;

  char* token = strtok(text, ",");
  while (token != NULL) {
    if (count >= NUM_SERVOS) {
      Serial.println(F("ERR too many values"));
      return;
    }
    char* end;
    long value = strtol(token, &end, 10);
    while (*end == ' ') end++;
    if (end == token || *end != '\0') {
      Serial.println(F("ERR not a number"));
      return;
    }
    values[count++] = value;
    token = strtok(NULL, ",");
  }

  if (count != NUM_SERVOS) {
    Serial.print(F("ERR expected "));
    Serial.print(NUM_SERVOS);
    Serial.println(F(" values"));
    return;
  }

  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    targetAngle[i] = clampAngle(i, values[i]);
  }
}

// Reads whatever has arrived over USB without ever waiting for more,
// so the servos keep moving smoothly while data trickles in.
void readSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();

    if (c == '<') {                       // start of a new packet
      readingPacket = true;
      packetLength = 0;
    } else if (c == '>') {                // end of packet
      if (readingPacket) {
        packet[packetLength] = '\0';
        handlePacket(packet);
      }
      readingPacket = false;
    } else if (readingPacket) {           // inside a packet
      if (packetLength < sizeof(packet) - 1) {
        packet[packetLength++] = c;
      } else {
        readingPacket = false;
        Serial.println(F("ERR packet too long"));
      }
    } else if (c == 'H' || c == 'h') {    // single-letter commands
      goHome();
    } else if (c == 'L' || c == 'l') {
      printLimits();
    } else if (c == '?') {
      printStatus();
    }
    // anything else (newlines, spaces) is ignored
  }
}

// Moves every servo a small step toward its target, no faster than MAX_SPEED.
void updateServos() {
  unsigned long now = millis();
  unsigned long elapsed = now - lastUpdateMs;
  if (elapsed < UPDATE_INTERVAL_MS) return;
  lastUpdateMs = now;

  float seconds = elapsed / 1000.0;
  if (seconds > 0.05) seconds = 0.05;     // avoid a big jump after a pause

  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    float difference = targetAngle[i] - currentAngle[i];
    if (difference == 0) continue;

    float maxStep = MAX_SPEED[i] * seconds;
    if (fabs(difference) <= maxStep) {
      currentAngle[i] = targetAngle[i];
    } else if (difference > 0) {
      currentAngle[i] += maxStep;
    } else {
      currentAngle[i] -= maxStep;
    }
    servos[i].writeMicroseconds(angleToMicros(currentAngle[i]));
  }
}

void setup() {
  Serial.begin(BAUD_RATE);

  // Attach the servos one at a time, already set to HOME, so they don't all
  // jerk at once and pull a big current spike from the power supply.
  for (uint8_t i = 0; i < NUM_SERVOS; i++) {
    currentAngle[i] = clampAngle(i, HOME_ANGLE[i]);
    targetAngle[i] = currentAngle[i];
    servos[i].writeMicroseconds(angleToMicros(currentAngle[i]));
    servos[i].attach(SERVO_PINS[i], SERVO_MIN_US, SERVO_MAX_US);
    servos[i].writeMicroseconds(angleToMicros(currentAngle[i]));  // again, now with the full pulse range
    delay(200);
  }

  lastUpdateMs = millis();
  Serial.println(F("READY"));
  printLimits();
}

void loop() {
  readSerial();
  updateServos();
}
