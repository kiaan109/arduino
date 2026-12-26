/*
  Lane Changer - Arduino Uno + 16x2 I2C LCD + one 3-pin switch

  Switch on the GND side   -> car is on the TOP row
  Switch on the other side -> car is on the BOTTOM row
  Dodge the obstacles. Each one you pass is 1 point, and the game speeds up.

  Wiring
    LCD GND -> GND        Switch middle leg    -> pin 2
    LCD VCC -> 5V         Switch one outer leg -> GND
    LCD SDA -> A4         Switch other leg     -> nothing
    LCD SCL -> A5

  Library: "LiquidCrystal I2C" by Frank de Brabander
  (Arduino IDE: Sketch > Include Library > Manage Libraries)
*/

#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// ---------- Settings you may want to change ----------
const byte LCD_ADDRESS = 0x27;  // if the screen stays blank, try 0x3F
const byte SWITCH_PIN = 2;

const int START_STEP_MS = 400;  // time per step at the start (bigger = slower)
const int MIN_STEP_MS = 160;    // fastest the game can get
const int SPEEDUP_MS = 5;       // how much faster it gets per point

const byte MIN_GAP = 2;         // empty spaces between obstacles
const byte MAX_GAP = 5;         // (below 1, some obstacles can't be dodged)
// -----------------------------------------------------

LiquidCrystal_I2C lcd(LCD_ADDRESS, 16, 2);

const byte TOP = 0;
const byte BOTTOM = 1;

// Columns 0-11 are the road, 12 is a divider, 13-15 show score (top) and best (bottom).
const byte ROAD_LENGTH = 12;
const byte CAR_COLUMN = 1;      // front of the car, the back is one column to the left
const int MAX_SCORE = 999;      // three digits is all that fits

const byte CAR_BACK_CHAR = 1;
const byte CAR_FRONT_CHAR = 2;
const byte OBSTACLE_CHAR = 3;

// The car is two characters wide, seen from the side and driving right.
byte carBackShape[8] = {
  B00000,
  B00000,
  B00111,
  B01001,
  B11111,
  B11111,
  B01100,
  B00000
};

byte carFrontShape[8] = {
  B00000,
  B00000,
  B11000,
  B00100,
  B11111,
  B11111,
  B00110,
  B00000
};

byte obstacleShape[8] = {
  B00000,
  B11111,
  B10101,
  B11011,
  B11011,
  B10101,
  B11111,
  B00000
};

bool obstacles[2][ROAD_LENGTH];
byte shown[2][ROAD_LENGTH];     // what is on the LCD now, so only changes are sent
byte stepsToNextObstacle;
int score;
int best = 0;

bool switchPressed() {
  return digitalRead(SWITCH_PIN) == LOW;  // LOW because the switch connects pin 2 to GND
}

// Waits for the switch to be turned off and then on again.
void waitForNewPress() {
  while (switchPressed()) delay(5);
  delay(30);
  while (!switchPressed()) delay(5);
  delay(30);
}

void drawCell(byte row, byte column, byte character) {
  if (shown[row][column] == character) return;
  lcd.setCursor(column, row);
  lcd.write(character);
  shown[row][column] = character;
}

void drawRoad(byte carRow) {
  for (byte row = 0; row < 2; row++) {
    for (byte column = 0; column < ROAD_LENGTH; column++) {
      byte character = ' ';
      if (obstacles[row][column]) character = OBSTACLE_CHAR;
      if (row == carRow && column == CAR_COLUMN - 1) character = CAR_BACK_CHAR;
      if (row == carRow && column == CAR_COLUMN) character = CAR_FRONT_CHAR;
      drawCell(row, column, character);
    }
  }
}

void drawNumber(byte row, int number) {
  lcd.setCursor(13, row);
  if (number < 100) lcd.print(' ');
  if (number < 10) lcd.print(' ');
  lcd.print(number);
}

void startRound() {
  score = 0;
  stepsToNextObstacle = 0;

  lcd.clear();
  for (byte row = 0; row < 2; row++) {
    for (byte column = 0; column < ROAD_LENGTH; column++) {
      obstacles[row][column] = false;
      shown[row][column] = ' ';
    }
    lcd.setCursor(ROAD_LENGTH, row);
    lcd.print('|');
  }
  drawNumber(TOP, score);
  drawNumber(BOTTOM, best);
}

// Moves everything on the road one space to the left.
void moveObstacles() {
  bool passedCar = obstacles[TOP][CAR_COLUMN] || obstacles[BOTTOM][CAR_COLUMN];

  for (byte row = 0; row < 2; row++) {
    for (byte column = 0; column < ROAD_LENGTH - 1; column++) {
      obstacles[row][column] = obstacles[row][column + 1];
    }
    obstacles[row][ROAD_LENGTH - 1] = false;
  }

  if (stepsToNextObstacle == 0) {
    obstacles[random(2)][ROAD_LENGTH - 1] = true;
    stepsToNextObstacle = random(MIN_GAP, MAX_GAP + 1);
  } else {
    stepsToNextObstacle--;
  }

  if (passedCar && score < MAX_SCORE) {
    score++;
    drawNumber(TOP, score);
  }
}

// Runs one game and returns the row the car crashed on.
byte playRound() {
  startRound();
  unsigned long lastStep = millis();

  while (true) {
    int stepTime = max(MIN_STEP_MS, START_STEP_MS - score * SPEEDUP_MS);
    if (millis() - lastStep >= (unsigned long)stepTime) {
      lastStep = millis();
      moveObstacles();
    }

    byte carRow = switchPressed() ? TOP : BOTTOM;
    drawRoad(carRow);
    if (obstacles[carRow][CAR_COLUMN]) return carRow;

    delay(5);
  }
}

void showCrash(byte carRow) {
  for (byte i = 0; i < 4; i++) {
    drawCell(carRow, CAR_COLUMN - 1, '*');
    drawCell(carRow, CAR_COLUMN, '*');
    delay(150);
    drawCell(carRow, CAR_COLUMN - 1, CAR_BACK_CHAR);
    drawCell(carRow, CAR_COLUMN, CAR_FRONT_CHAR);
    delay(150);
  }
}

void showGameOver() {
  lcd.clear();
  lcd.setCursor(3, 0);
  lcd.print(F("GAME OVER"));
  lcd.setCursor(0, 1);
  lcd.print(F("Score "));
  lcd.print(score);
  lcd.setCursor(10, 1);
  lcd.print(F("Hi "));
  lcd.print(best);
}

void setup() {
  pinMode(SWITCH_PIN, INPUT_PULLUP);

  lcd.init();
  lcd.backlight();
  lcd.createChar(CAR_BACK_CHAR, carBackShape);
  lcd.createChar(CAR_FRONT_CHAR, carFrontShape);
  lcd.createChar(OBSTACLE_CHAR, obstacleShape);

  lcd.clear();
  lcd.setCursor(2, 0);
  lcd.print(F("LANE CHANGER"));
  lcd.setCursor(1, 1);
  lcd.print(F("Flip to start"));

  waitForNewPress();
  randomSeed(micros());  // the moment you flip is different every time
}

void loop() {
  byte crashRow = playRound();
  if (score > best) best = score;
  showCrash(crashRow);
  showGameOver();
  waitForNewPress();
}
