/*
 * ============================================================================
 *  Rain wipers: two SG90 servos and a raindrop sensor
 *  More rain makes the wipers faster. No rain makes them rest.
 * ============================================================================
 *
 *  WHAT IT DOES
 *    Adds the function ServoSpeed(angle, speed) to every servo you create
 *    with the normal Arduino Servo library.
 *
 *      s1.ServoSpeed(45, 20);
 *
 *      angle : target position, 0 to 180 degrees
 *      speed : 1 (slowest) to 100 (fastest)
 *
 * ----------------------------------------------------------------------------
 *  WHERE THE WIPER CODE IS
 *
 *    Scroll to the very bottom, to the part called YOUR CODE.
 *    You do not need to change anything above it.
 *
 * ----------------------------------------------------------------------------
 *  WIRING
 *
 *    Raindrop sensor: VCC -> 5V, GND -> GND, AO -> A4
 *
 *    Each servo:
 *    Brown  wire -> GND
 *    Red    wire -> 5V
 *    Orange wire -> the pin you give to attach()
 *
 *    With two or more servos, use a separate 5V supply for the red wires and
 *    connect the GND of that supply to the GND of the Arduino.
 *
 * ----------------------------------------------------------------------------
 *  ALL FUNCTIONS AT A GLANCE
 *
 *    A move that waits until it is finished
 *      s1.ServoSpeed(angle, speed)          go to an angle at a speed
 *
 *    A move that starts and lets your code carry on
 *      s1.StartServoSpeed(angle, speed)
 *      UpdateServos()                       call this often in loop()
 *      WaitForServos()                      or wait here for all of them
 *
 *    Control during a move
 *      s1.Stop()     s1.Pause()     s1.Resume()     StopServos()
 *
 *    Settings
 *      s1.SetLimits(lowest, highest)        never go outside these angles
 *      s1.SetReversed(true)                 swap 0 and 180
 *      s1.SetSmooth(true)                   start and stop gently
 *
 *    Questions you can ask
 *      s1.IsMoving()        s1.IsPaused()        s1.CurrentAngle()
 *      s1.TargetAngle()     s1.TimeLeft()        ServosMoving()
 *
 *    Finding problems
 *      s1.HasError()        s1.LastError()       s1.ClearError()
 *      s1.PrintError(Serial)                     s1.PrintStatus(Serial)
 *
 *    The normal library functions, such as s1.write(90), still work.
 *
 * ============================================================================
 */

#include <Arduino.h>
#include <Servo.h>

// ============================================================================
//  CONFIGURATION
//  You can change the values in this section.
// ============================================================================

// Set this to 1 to print problems to the Serial Monitor automatically.
// Your setup() must then contain Serial.begin(9600);
#ifndef SERVO_SPEED_DEBUG
#define SERVO_SPEED_DEBUG 0
#endif

// Time for a full 0 to 180 degree move at speed 100, in milliseconds.
// Use a bigger number if your servo cannot keep up at speed 100.
const float SERVO_FULL_SWEEP_MS = 450.0;

// Pulse lengths for 0 and 180 degrees, in microseconds.
// If a servo buzzes at one end, move that number slightly closer to 1500.
const int SERVO_PULSE_AT_0 = 544;
const int SERVO_PULSE_AT_180 = 2400;

// Time between position updates while a servo is moving, in milliseconds.
const unsigned long SERVO_UPDATE_MS = 10;

// ============================================================================
//  FIXED VALUES
//  These describe the servo and the Servo library. Leave them as they are.
// ============================================================================

// Range of angles an SG90 can reach
const int SERVO_LOWEST_ANGLE = 0;
const int SERVO_HIGHEST_ANGLE = 180;

// Range of speeds accepted by ServoSpeed()
const int SERVO_LOWEST_SPEED = 1;
const int SERVO_HIGHEST_SPEED = 100;

// Pulse lengths that are safe to give to attach(pin, pulseAt0, pulseAt180).
// The Servo library stores these in a small space, and values far outside
// this range would turn into wrong numbers without any warning.
const int SERVO_PULSE_AT_0_MIN = 400;
const int SERVO_PULSE_AT_0_MAX = 1050;
const int SERVO_PULSE_AT_180_MIN = 1900;
const int SERVO_PULSE_AT_180_MAX = 2700;

// A smooth move is 1.5 times faster in the middle than on average, so it gets
// 1.5 times longer. That way it never asks for more than the chosen speed.
const float SERVO_SMOOTH_FACTOR = 1.5;

// Value the Servo library returns when it has no room for another servo
#ifndef INVALID_SERVO
#define INVALID_SERVO 255
#endif

// ============================================================================
//  ERROR CODES
//  s1.LastError() returns one of these.
// ============================================================================

enum ServoSpeedError : uint8_t {
  SERVO_OK = 0,             // no problem

  // Problems that stop the command from running
  SERVO_NOT_ATTACHED,       // attach() was not called, or it failed
  SERVO_BAD_PIN,            // this board does not have that pin
  SERVO_BAD_PULSES,         // pulse lengths given to attach() are not usable
  SERVO_TOO_MANY,           // the board cannot run any more servos
  SERVO_BAD_LIMITS,         // SetLimits() needs 0 <= lowest < highest <= 180

  // Warnings: the command still runs, with the nearest allowed value
  SERVO_ANGLE_LIMITED,      // the angle was outside the allowed range
  SERVO_SPEED_LIMITED       // the speed was outside the allowed range
};

/*
 * Turns an error code into a sentence you can read.
 * The F() keeps the text out of the Arduino's small working memory.
 */
inline const __FlashStringHelper* ServoErrorText(uint8_t error) {
  switch (error) {
    case SERVO_OK:
      return F("No problem");
    case SERVO_NOT_ATTACHED:
      return F("Servo is not attached. Call attach(pin) in setup() first");
    case SERVO_BAD_PIN:
      return F("This board does not have that pin");
    case SERVO_BAD_PULSES:
      return F("Pulse lengths must be 400-1050 for 0 and 1900-2700 for 180");
    case SERVO_TOO_MANY:
      return F("This board cannot run any more servos");
    case SERVO_BAD_LIMITS:
      return F("Limits must be 0 to 180, with the lowest one first");
    case SERVO_ANGLE_LIMITED:
      return F("Angle was out of range, so the nearest allowed one was used");
    case SERVO_SPEED_LIMITED:
      return F("Speed was out of range, so the nearest allowed one was used");
    default:
      return F("Unknown problem");
  }
}

// ============================================================================
//  SPEED SERVO
//  A normal Servo with extra functions added to it.
// ============================================================================

class SpeedServo : public Servo {
  public:

    // ========================================================================
    //  CREATING A SERVO
    // ========================================================================

    /*
     * Runs when you write  Servo s1;
     * Gives every setting a known starting value.
     */
    SpeedServo() {
      nextServo = nullptr;
      startTime = 0;
      moveTime = 0;
      pauseTime = 0;
      pulseAt0 = SERVO_PULSE_AT_0;
      pulseAt180 = SERVO_PULSE_AT_180;
      startPulse = 0;
      targetPulse = 0;
      servoPin = -1;
      ready = false;
      moving = false;
      paused = false;
      lastError = SERVO_OK;
      lowestAngle = SERVO_LOWEST_ANGLE;
      highestAngle = SERVO_HIGHEST_ANGLE;
      reversed = false;
      smooth = false;
    }

    /*
     * Runs when a servo variable disappears, for example at the end of a
     * function. Takes it off the list so UpdateServos() never touches it.
     */
    ~SpeedServo() {
      removeFromList();
    }

    // Copying a servo would leave two variables fighting over one motor, so it
    // is not allowed. To give a servo to your own function, add an & sign:
    //   void wave(Servo &servo) { servo.ServoSpeed(90, 50); }
    SpeedServo(const SpeedServo &other) = delete;
    SpeedServo &operator=(const SpeedServo &other) = delete;

    // ========================================================================
    //  CONNECTING A SERVO
    // ========================================================================

    /*
     * Connects the servo to a pin. Call this once for each servo in setup().
     *
     *   s1.attach(9);
     */
    uint8_t attach(int pin) {
      return attach(pin, SERVO_PULSE_AT_0, SERVO_PULSE_AT_180);
    }

    /*
     * Connects the servo to a pin with your own pulse lengths, for a servo
     * that does not quite reach 0 or 180 degrees.
     *
     *   s1.attach(9, 500, 2400);
     *
     * Returns INVALID_SERVO (255) if the servo could not be connected.
     */
    uint8_t attach(int pin, int newPulseAt0, int newPulseAt180) {
      ClearError();

      if (!isPinUsable(pin)) {
        setError(SERVO_BAD_PIN);
        return INVALID_SERVO;
      }

      if (!arePulsesUsable(newPulseAt0, newPulseAt180)) {
        setError(SERVO_BAD_PULSES);
        return INVALID_SERVO;
      }

      // Forget any move that was running on the old pin
      cancelMove();

      uint8_t channel = Servo::attach(pin, newPulseAt0, newPulseAt180);
      if (channel == INVALID_SERVO) {
        setError(SERVO_TOO_MANY);
        return INVALID_SERVO;
      }

      servoPin = pin;
      pulseAt0 = newPulseAt0;
      pulseAt180 = newPulseAt180;
      ready = true;
      addToList();

      return channel;
    }

    /*
     * Disconnects the servo. It goes loose and can be turned by hand.
     * Call attach() again to use it again.
     */
    void detach() {
      if (!ready) {
        return;
      }

      cancelMove();
      Servo::detach();
      ready = false;
      removeFromList();
    }

    /*
     * Returns true if the servo is connected and can be used.
     */
    bool attached() {
      return ready;
    }

    // ========================================================================
    //  NORMAL LIBRARY FUNCTIONS
    //  These work as they always did: full speed, and without using the
    //  settings for limits and reversed. They also end any move that is still
    //  running, so the two never fight over the servo.
    // ========================================================================

    // Jumps to an angle at full speed.
    void write(int value) {
      cancelMove();
      Servo::write(value);
    }

    // Jumps to a pulse length at full speed.
    void writeMicroseconds(int value) {
      cancelMove();
      Servo::writeMicroseconds(value);
    }

    // ========================================================================
    //  THE MAIN FUNCTION
    // ========================================================================

    /*
     * Moves the servo to an angle at a chosen speed. The next line of your
     * code runs after the servo has arrived.
     *
     *   angle : 0 to 180 degrees
     *   speed : 1 (slowest) to 100 (fastest)
     *
     *   s1.ServoSpeed(45, 20);
     *
     * Returns true if the move was made, and false if there was a problem.
     */
    bool ServoSpeed(int angle, int speed) {
      if (!StartServoSpeed(angle, speed)) {
        return false;
      }
      WaitUntilDone();
      return true;
    }

    // ========================================================================
    //  MOVING SEVERAL SERVOS AT THE SAME TIME
    //  Start the moves first, then wait for all of them:
    //
    //    s1.StartServoSpeed(180, 30);
    //    s2.StartServoSpeed(0, 60);
    //    WaitForServos();
    //
    //  If you do not call WaitForServos(), call UpdateServos() often in
    //  loop() and avoid long delays, because that is what moves the servos.
    // ========================================================================

    /*
     * Starts a move to an angle at a chosen speed and returns right away.
     */
    bool StartServoSpeed(int angle, int speed) {
      ClearError();

      if (!checkReady()) {
        return false;
      }

      angle = limitAngle(angle);
      speed = limitSpeed(speed);

      startMove(angle, calculateMoveTime(angle, speed));
      return true;
    }

    /*
     * Moves this servo one small step further, if it is time to do so.
     * Returns true while the servo is still on its way.
     *
     * UpdateServos() calls this for every servo, so you rarely need it.
     */
    bool Update() {
      if (!IsMoving()) {
        return false;
      }

      // Subtracting like this keeps working when millis() starts again from
      // zero, which happens after the Arduino has been on for about 50 days.
      unsigned long elapsedTime = millis() - startTime;

      if (elapsedTime >= moveTime) {
        // Finish exactly on the target
        Servo::writeMicroseconds(targetPulse);
        moving = false;
        return false;
      }

      float progress = (float)elapsedTime / (float)moveTime;
      if (smooth) {
        progress = smoothProgress(progress);
      }

      float distance = targetPulse - startPulse;
      Servo::writeMicroseconds(roundToInt(startPulse + distance * progress));
      return true;
    }

    /*
     * Waits until this servo has arrived. Other servos keep moving too.
     * A paused servo does not count as moving, so this can never get stuck.
     */
    void WaitUntilDone() {
      while (true) {
        UpdateAll();
        if (!IsMoving()) {
          return;
        }
        delay(SERVO_UPDATE_MS);
      }
    }

    // ========================================================================
    //  CONTROL DURING A MOVE
    // ========================================================================

    /*
     * Ends the move. The servo holds the position it has reached.
     */
    void Stop() {
      cancelMove();
    }

    /*
     * Holds the servo still until you call Resume().
     */
    void Pause() {
      if (!IsMoving()) {
        return;
      }
      pauseTime = millis();
      paused = true;
    }

    /*
     * Carries on with a paused move from the same place.
     */
    void Resume() {
      if (!paused) {
        return;
      }

      // Move the start time forward by the length of the pause
      startTime += millis() - pauseTime;
      paused = false;
    }

    // ========================================================================
    //  SETTINGS
    //  Set these in setup(). They do not move the servo by themselves, and
    //  they are used from the next move onwards.
    // ========================================================================

    /*
     * Keeps the servo between two angles, to protect whatever it is moving.
     *
     *   s1.SetLimits(20, 160);
     */
    bool SetLimits(int lowest, int highest) {
      ClearError();

      bool insideRange = lowest >= SERVO_LOWEST_ANGLE && highest <= SERVO_HIGHEST_ANGLE;
      if (!insideRange || lowest >= highest) {
        setError(SERVO_BAD_LIMITS);
        return false;
      }

      lowestAngle = lowest;
      highestAngle = highest;
      return true;
    }

    /*
     * Swaps the direction, so 0 becomes 180 and 180 becomes 0.
     * Useful when two servos are mounted facing each other.
     *
     *   s2.SetReversed(true);
     */
    void SetReversed(bool on) {
      reversed = on;
    }

    /*
     * Makes moves start and stop gently instead of suddenly.
     * Moves at a chosen speed take 1.5 times as long when this is on.
     *
     *   s1.SetSmooth(true);
     */
    void SetSmooth(bool on) {
      smooth = on;
    }

    // ========================================================================
    //  QUESTIONS YOU CAN ASK
    // ========================================================================

    /*
     * Returns true while the servo is on its way to an angle.
     */
    bool IsMoving() {
      return moving && !paused;
    }

    /*
     * Returns true after Pause(), until you call Resume() or Stop().
     */
    bool IsPaused() {
      return paused;
    }

    /*
     * Returns the angle most recently sent to the servo.
     * An SG90 cannot report its real position, so if something is blocking
     * the servo, this number will not show it.
     */
    int CurrentAngle() {
      return pulseToAngle(Servo::readMicroseconds());
    }

    /*
     * Returns the angle the servo is going to.
     * When it is not going anywhere, this is the current angle.
     */
    int TargetAngle() {
      if (moving) {
        return pulseToAngle(targetPulse);
      }
      return CurrentAngle();
    }

    /*
     * Returns how many milliseconds of the move are left.
     */
    unsigned long TimeLeft() {
      if (!moving) {
        return 0;
      }
      return moveTime - timePassed();
    }

    // ========================================================================
    //  FINDING PROBLEMS
    // ========================================================================

    /*
     * Returns true if the last command had a problem or a warning.
     */
    bool HasError() {
      return lastError != SERVO_OK;
    }

    /*
     * Returns the problem from the last command, such as SERVO_NOT_ATTACHED.
     * The full list is under ERROR CODES near the top of this file.
     */
    uint8_t LastError() {
      return lastError;
    }

    /*
     * Forgets the last problem. Every new command does this by itself.
     */
    void ClearError() {
      lastError = SERVO_OK;
    }

    /*
     * Prints the last problem in words.
     *
     *   if (s1.HasError()) {
     *     s1.PrintError(Serial);
     *   }
     */
    void PrintError(Print &output) {
      printName(output);
      output.println(ServoErrorText(lastError));
    }

    /*
     * Prints what the servo is doing right now.
     *
     *   s1.PrintStatus(Serial);
     */
    void PrintStatus(Print &output) {
      printName(output);

      if (!ready) {
        output.println(F("not attached"));
        return;
      }

      output.print(F("angle "));
      output.print(CurrentAngle());

      if (moving) {
        output.print(paused ? F(", paused on the way to ") : F(", moving to "));
        output.print(TargetAngle());
        output.print(F(", "));
        output.print(TimeLeft());
        output.print(F(" ms left"));
      } else {
        output.print(F(", not moving"));
      }

      output.println();
    }

    // ========================================================================
    //  ALL SERVOS TOGETHER
    //  The short versions at the end of this file, such as UpdateServos(),
    //  are easier to use.
    // ========================================================================

    // Moves every servo one small step further.
    static void UpdateAll() {
      for (SpeedServo *servo = firstServo(); servo != nullptr; servo = servo->nextServo) {
        servo->Update();
      }
    }

    // Returns true while at least one servo is moving.
    static bool AnyMoving() {
      for (SpeedServo *servo = firstServo(); servo != nullptr; servo = servo->nextServo) {
        if (servo->IsMoving()) {
          return true;
        }
      }
      return false;
    }

    // Stops every servo where it is.
    static void StopAll() {
      for (SpeedServo *servo = firstServo(); servo != nullptr; servo = servo->nextServo) {
        servo->Stop();
      }
    }

  private:

    // ----- STORED VALUES -----
    //  Each servo has its own copy of these.

    SpeedServo *nextServo;      // next servo on the list of attached servos

    unsigned long startTime;    // when the move started
    unsigned long moveTime;     // how long the move takes
    unsigned long pauseTime;    // when the move was paused

    int pulseAt0;               // pulse length for 0 degrees
    int pulseAt180;             // pulse length for 180 degrees
    int startPulse;             // where the move started
    int targetPulse;            // where the move ends
    int servoPin;               // pin number, or -1 before attach()

    int lowestAngle;            // set by SetLimits()
    int highestAngle;           // set by SetLimits()
    bool reversed;              // set by SetReversed()
    bool smooth;                // set by SetSmooth()

    bool ready;                 // true after a successful attach()
    bool moving;                // true during a move, also while paused
    bool paused;                // true between Pause() and Resume()
    uint8_t lastError;          // one of the ERROR CODES

    // ----- CHECKS -----

    bool checkReady() {
      if (!ready) {
        setError(SERVO_NOT_ATTACHED);
      }
      return ready;
    }

    bool isPinUsable(int pin) {
#ifdef NUM_DIGITAL_PINS
      return pin >= 0 && pin < (int)NUM_DIGITAL_PINS;
#else
      return pin >= 0;
#endif
    }

    bool arePulsesUsable(int at0, int at180) {
      return at0 >= SERVO_PULSE_AT_0_MIN && at0 <= SERVO_PULSE_AT_0_MAX &&
             at180 >= SERVO_PULSE_AT_180_MIN && at180 <= SERVO_PULSE_AT_180_MAX;
    }

    int limitAngle(int angle) {
      int allowed = constrain(angle, lowestAngle, highestAngle);
      if (allowed != angle) {
        setWarning(SERVO_ANGLE_LIMITED);
      }
      return allowed;
    }

    int limitSpeed(int speed) {
      int allowed = constrain(speed, SERVO_LOWEST_SPEED, SERVO_HIGHEST_SPEED);
      if (allowed != speed) {
        setWarning(SERVO_SPEED_LIMITED);
      }
      return allowed;
    }

    // ----- CALCULATIONS -----

    int roundToInt(float value) {
      return (int)(value + 0.5);
    }

    /*
     * Angle in degrees -> pulse length, using the reversed setting.
     */
    int angleToPulse(int angle) {
      int realAngle = reversed ? SERVO_HIGHEST_ANGLE - angle : angle;
      float range = pulseAt180 - pulseAt0;
      return roundToInt(pulseAt0 + range * realAngle / SERVO_HIGHEST_ANGLE);
    }

    /*
     * Pulse length -> angle in degrees. The opposite of angleToPulse().
     */
    int pulseToAngle(int pulse) {
      float range = pulseAt180 - pulseAt0;
      float realAngle = (pulse - pulseAt0) * (float)SERVO_HIGHEST_ANGLE / range;

      if (reversed) {
        realAngle = SERVO_HIGHEST_ANGLE - realAngle;
      }

      realAngle = constrain(realAngle, SERVO_LOWEST_ANGLE, SERVO_HIGHEST_ANGLE);
      return roundToInt(realAngle);
    }

    /*
     * How long a move to an angle takes at a speed, in milliseconds.
     */
    unsigned long calculateMoveTime(int angle, int speed) {
      float range = pulseAt180 - pulseAt0;
      float distance = fabs((float)angleToPulse(angle) - Servo::readMicroseconds());
      float time = distance / range * SERVO_FULL_SWEEP_MS * SERVO_HIGHEST_SPEED / speed;

      if (smooth) {
        time = time * SERVO_SMOOTH_FACTOR;
      }

      return (unsigned long)time;
    }

    /*
     * Turns steady progress (0.0 to 1.0) into progress with a gentle start
     * and a gentle stop.
     */
    float smoothProgress(float progress) {
      return progress * progress * (3.0 - 2.0 * progress);
    }

    /*
     * How much of the move's time has passed, never more than the whole move.
     */
    unsigned long timePassed() {
      unsigned long now = paused ? pauseTime : millis();
      unsigned long passed = now - startTime;
      return passed < moveTime ? passed : moveTime;
    }

    // ----- STARTING AND ENDING MOVES -----

    void startMove(int angle, unsigned long time) {
      startPulse = Servo::readMicroseconds();
      targetPulse = angleToPulse(angle);
      moveTime = time;
      startTime = millis();
      paused = false;
      moving = true;
    }

    void cancelMove() {
      moving = false;
      paused = false;
    }

    // ----- REMEMBERING PROBLEMS -----

    void setError(uint8_t error) {
      lastError = error;
#if SERVO_SPEED_DEBUG
      PrintError(Serial);
#endif
    }

    // Keeps the first warning if a command causes two of them
    void setWarning(uint8_t warning) {
      if (lastError == SERVO_OK) {
        setError(warning);
      }
    }

    void printName(Print &output) {
      output.print(F("Servo on pin "));
      if (servoPin < 0) {
        output.print(F("(none)"));
      } else {
        output.print(servoPin);
      }
      output.print(F(": "));
    }

    // ----- LIST OF ATTACHED SERVOS -----
    //  Each servo points to the next one, so there is no fixed maximum here.

    static SpeedServo *&firstServo() {
      static SpeedServo *first = nullptr;
      return first;
    }

    void addToList() {
      removeFromList();          // never put the same servo on the list twice
      nextServo = firstServo();
      firstServo() = this;
    }

    void removeFromList() {
      SpeedServo **link = &firstServo();
      while (*link != nullptr) {
        if (*link == this) {
          *link = nextServo;
          nextServo = nullptr;
          return;
        }
        link = &(*link)->nextServo;
      }
    }
};

// ============================================================================
//  SHORT FUNCTIONS FOR ALL SERVOS
// ============================================================================

/*
 * Keeps all started moves going. Call it often in loop().
 */
inline void UpdateServos() {
  SpeedServo::UpdateAll();
}

// Returns true while at least one servo is moving.
inline bool ServosMoving() {
  return SpeedServo::AnyMoving();
}

/*
 * Waits until every servo has arrived.
 * A paused servo does not count as moving, so this can never get stuck.
 */
inline void WaitForServos() {
  while (true) {
    UpdateServos();
    if (!ServosMoving()) {
      return;
    }
    delay(SERVO_UPDATE_MS);
  }
}

// Stops every servo where it is.
inline void StopServos() {
  SpeedServo::StopAll();
}

// ============================================================================
//  MAKE "Servo" MEAN "SpeedServo"
//  From here on,  Servo s1;  creates a servo that has ServoSpeed().
//  This has to stay above the line  Servo s1;
// ============================================================================

#define Servo SpeedServo

// ############################################################################
//
//  YOUR CODE
//  Everything you write goes below this line.
//
// ############################################################################

Servo s1;
Servo s2;
int rdj = A4;              // raindrop sensor, AO pin

// Wiper positions (degrees)
int a = 0;                 // resting position
int b = 120;               // other end of the wipe

// Wiper speeds (1 to 100)
int slowSpeed = 15;        // light rain
int fastSpeed = 80;        // heavy rain

// Sensor readings. Change these two after testing your own sensor.
int dryReading = 1000;     // reading when the sensor is completely dry
int wetReading = 300;      // reading when the sensor is very wet

// How much rain starts and stops the wipers (percent).
// The gap between them keeps the wipers from switching on and off quickly.
int startRain = 15;
int stopRain = 8;

bool raining = false;

void setup() {
  Serial.begin(9600);

  // Setting the angle before attach() makes the wipers start at a
  s1.write(a);
  s2.write(a);
  s1.attach(9);            // pin of the first servo
  s2.attach(10);           // pin of the second servo
  delay(1000);
}

void loop() {
  int rain = readRain();

  if (rain >= startRain) {
    raining = true;
  } else if (rain <= stopRain) {
    raining = false;
  }

  if (raining) {
    // More rain gives a higher speed
    int wiperSpeed = map(rain, stopRain, 100, slowSpeed, fastSpeed);
    moveWipers(b, wiperSpeed);
    moveWipers(a, wiperSpeed);
  } else {
    // No rain: rest at a and keep checking
    moveWipers(a, slowSpeed);
    delay(200);
  }
}

// Returns how much it is raining, from 0 (dry) to 100 (very wet)
int readRain() {
  // Use the average of 10 readings, because a single one can jump around
  long total = 0;
  for (int i = 0; i < 10; i++) {
    total += analogRead(rdj);
    delay(2);
  }
  int reading = total / 10;

  int rain = map(reading, dryReading, wetReading, 0, 100);
  rain = constrain(rain, 0, 100);

  Serial.print("Sensor reading: ");
  Serial.print(reading);
  Serial.print("   Rain: ");
  Serial.print(rain);
  Serial.println("%");

  return rain;
}

// Moves both wipers together and waits until they arrive
void moveWipers(int angle, int wiperSpeed) {
  s1.StartServoSpeed(angle, wiperSpeed);
  s2.StartServoSpeed(angle, wiperSpeed);
  WaitForServos();
}
