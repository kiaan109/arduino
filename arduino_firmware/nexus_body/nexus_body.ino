/*
 * NEXUS Robot Body Controller
 * Arduino Mega firmware — controls motors, servos, sensors, LEDs
 *
 * WIRING:
 * ─────────────────────────────────────────────────────────────
 * MOTORS (L298N Motor Driver):
 *   Left Motor:   IN1=22, IN2=23, ENA=5 (PWM)
 *   Right Motor:  IN3=24, IN4=25, ENB=6 (PWM)
 *
 * SERVOS (connect to servo shield or directly):
 *   Servo 0-17:  PWM pins 30-47 (use Servo library)
 *   Or use PCA9685 I2C servo driver board for 16 servos
 *
 * ULTRASONIC SENSORS (HC-SR04):
 *   Front:  TRIG=8,  ECHO=9
 *   Left:   TRIG=10, ECHO=11
 *   Right:  TRIG=12, ECHO=13
 *   Back:   TRIG=26, ECHO=27
 *
 * IMU (MPU-6050 via I2C):
 *   SDA=20, SCL=21 (Mega I2C)
 *
 * RGB LED:
 *   R=3, G=4, B=7 (PWM)
 *
 * BUZZER:
 *   Pin=28
 *
 * USB Serial: 115200 baud to Raspberry Pi
 */

#include <Arduino.h>
#include <Servo.h>
#include <ArduinoJson.h>

// ── Pin Definitions ────────────────────────────────────────────────────────
// Motors
#define M_L_IN1 22
#define M_L_IN2 23
#define M_L_PWM  5
#define M_R_IN3 24
#define M_R_IN4 25
#define M_R_PWM  6

// Ultrasonic
#define US_F_TRIG  8
#define US_F_ECHO  9
#define US_L_TRIG 10
#define US_L_ECHO 11
#define US_R_TRIG 12
#define US_R_ECHO 13

// LEDs & Buzzer
#define LED_R  3
#define LED_G  4
#define LED_B  7
#define BUZZER 28

// ── Servos ────────────────────────────────────────────────────────────────
#define NUM_SERVOS 18
Servo servos[NUM_SERVOS];
const int SERVO_PINS[NUM_SERVOS] = {
  30, 31, 32, 33, 34, 35, 36, 37,  // Head (0-1) + Right arm (2-7)
  38, 39, 40, 41, 42, 43, 44, 45,  // Left arm (8-15)
  46, 47                            // Torso (16-17)
};

// ── State ────────────────────────────────────────────────────────────────
int lastSensorReport = 0;
const int SENSOR_INTERVAL = 100; // ms

// ── Setup ────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);

  // Motor pins
  pinMode(M_L_IN1, OUTPUT); pinMode(M_L_IN2, OUTPUT); pinMode(M_L_PWM, OUTPUT);
  pinMode(M_R_IN3, OUTPUT); pinMode(M_R_IN4, OUTPUT); pinMode(M_R_PWM, OUTPUT);
  stopMotors();

  // Ultrasonic pins
  pinMode(US_F_TRIG, OUTPUT); pinMode(US_F_ECHO, INPUT);
  pinMode(US_L_TRIG, OUTPUT); pinMode(US_L_ECHO, INPUT);
  pinMode(US_R_TRIG, OUTPUT); pinMode(US_R_ECHO, INPUT);

  // LEDs & Buzzer
  pinMode(LED_R, OUTPUT); pinMode(LED_G, OUTPUT); pinMode(LED_B, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  // Servos
  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].attach(SERVO_PINS[i]);
    servos[i].write(90);  // Center all servos
    delay(20);
  }

  // Startup LED sequence
  setLED(0, 0, 255); delay(200);
  setLED(0, 255, 0); delay(200);
  setLED(0, 0, 0);

  // Ready tone
  tone(BUZZER, 880, 100); delay(150);
  tone(BUZZER, 1320, 100); delay(200);

  Serial.println("{\"type\":\"ready\",\"firmware\":\"NEXUS-Body-1.0\"}");
}

// ── Main Loop ────────────────────────────────────────────────────────────
void loop() {
  // Process incoming commands
  if (Serial.available() > 0) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() > 0) {
      processCommand(line);
    }
  }

  // Send sensor data periodically
  if (millis() - lastSensorReport >= SENSOR_INTERVAL) {
    reportSensors();
    lastSensorReport = millis();
  }
}

// ── Command Parser ────────────────────────────────────────────────────────
void processCommand(String json) {
  StaticJsonDocument<256> doc;
  DeserializationError err = deserializeJson(doc, json);
  if (err) return;

  const char* cmd = doc["cmd"];
  if (!cmd) return;

  if (strcmp(cmd, "motor") == 0) {
    int left = doc["left"] | 0;
    int right = doc["right"] | 0;
    setMotors(left, right);

  } else if (strcmp(cmd, "servo") == 0) {
    int id = doc["id"] | -1;
    int angle = doc["angle"] | 90;
    if (id >= 0 && id < NUM_SERVOS) {
      angle = constrain(angle, 0, 180);
      servos[id].write(angle);
    }

  } else if (strcmp(cmd, "led") == 0) {
    int r = doc["r"] | 0;
    int g = doc["g"] | 0;
    int b = doc["b"] | 0;
    setLED(r, g, b);

  } else if (strcmp(cmd, "tone") == 0) {
    int freq = doc["freq"] | 440;
    int ms = doc["ms"] | 100;
    tone(BUZZER, freq, ms);

  } else if (strcmp(cmd, "stop") == 0) {
    stopMotors();

  } else if (strcmp(cmd, "home") == 0) {
    homeServos();
  }
}

// ── Motor Control ────────────────────────────────────────────────────────
void setMotors(int left, int right) {
  // Left motor
  if (left >= 0) {
    digitalWrite(M_L_IN1, HIGH); digitalWrite(M_L_IN2, LOW);
  } else {
    digitalWrite(M_L_IN1, LOW); digitalWrite(M_L_IN2, HIGH);
    left = -left;
  }
  analogWrite(M_L_PWM, constrain(left, 0, 255));

  // Right motor
  if (right >= 0) {
    digitalWrite(M_R_IN3, HIGH); digitalWrite(M_R_IN4, LOW);
  } else {
    digitalWrite(M_R_IN3, LOW); digitalWrite(M_R_IN4, HIGH);
    right = -right;
  }
  analogWrite(M_R_PWM, constrain(right, 0, 255));
}

void stopMotors() {
  digitalWrite(M_L_IN1, LOW); digitalWrite(M_L_IN2, LOW);
  digitalWrite(M_R_IN3, LOW); digitalWrite(M_R_IN4, LOW);
  analogWrite(M_L_PWM, 0);
  analogWrite(M_R_PWM, 0);
}

// ── Sensors ───────────────────────────────────────────────────────────────
float readUltrasonic(int trigPin, int echoPin) {
  digitalWrite(trigPin, LOW); delayMicroseconds(2);
  digitalWrite(trigPin, HIGH); delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  long duration = pulseIn(echoPin, HIGH, 30000);
  if (duration == 0) return 999.0;
  return duration * 0.034 / 2.0;  // cm
}

void reportSensors() {
  float front = readUltrasonic(US_F_TRIG, US_F_ECHO);
  float left  = readUltrasonic(US_L_TRIG, US_L_ECHO);
  float right = readUltrasonic(US_R_TRIG, US_R_ECHO);

  StaticJsonDocument<128> doc;
  doc["type"] = "sensor";
  doc["front"] = front;
  doc["left"] = left;
  doc["right"] = right;
  serializeJson(doc, Serial);
  Serial.println();
}

// ── Utilities ────────────────────────────────────────────────────────────
void setLED(int r, int g, int b) {
  analogWrite(LED_R, r);
  analogWrite(LED_G, g);
  analogWrite(LED_B, b);
}

void homeServos() {
  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].write(90);
    delay(20);
  }
}
