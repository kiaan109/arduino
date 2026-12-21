# Hand-Controlled Robotic Arm

Move your hand in front of your iPad's camera and a 5-servo robotic arm copies you.

```
 iPad camera  ──Wi-Fi──▶  Laptop: hand_tracker.py  ──USB cable──▶  Arduino Uno: robotic_arm.ino  ──▶  5 servos
                          (OpenCV + MediaPipe find                    (Servo.h moves each               ▲
                           your hand, work out angles)                 servo smoothly)                   │
                                                                                          SMPS powers the servos
```

An Arduino is far too small to run OpenCV, so the work is split in two:

| Part | Runs on | Does |
|---|---|---|
| [`robotic_arm/robotic_arm.ino`](robotic_arm/robotic_arm.ino) | Arduino (Uno, Nano, Mega...) | Receives angles over USB and drives the servos with `Servo.h`, with speed limits and safe angle limits |
| [`hand_tracker/hand_tracker.py`](hand_tracker/hand_tracker.py) | Your computer (Windows, Mac, Linux) | Reads the iPad camera with OpenCV, finds 21 points on your hand with MediaPipe, turns them into angles |

| Your hand | Arm joint |
|---|---|
| Move left / right | **Base** turns |
| Move up / down | **Shoulder** lifts |
| Move closer to / farther from the camera | **Elbow** reaches |
| Tilt left / right | **Wrist** turns |
| Pinch thumb and index finger together | **Gripper** closes |

## 1. Parts and wiring

- Arduino Uno and its USB cable. The cable carries the data from the laptop **and** powers the Uno.
- 5 hobby servos (SG90, MG90S, MG996R...) on an arm frame
- **A 5 V (or 6 V) SMPS for the servos.** About 2 A for small SG90s, 5–10 A for MG996Rs.
  If your SMPS gives 12 V, put a buck converter set to 5–6 V between it and the servos: 12 V burns servos out.
- Jumper wires (a breadboard or servo shield makes it easier)

```
  Arduino                         Servos (3 wires each)
  ───────                         ─────────────────────
  pin 3   ──────────────────────  Base      signal  (orange / yellow wire)
  pin 5   ──────────────────────  Shoulder  signal
  pin 6   ──────────────────────  Elbow     signal
  pin 9   ──────────────────────  Wrist     signal
  pin 10  ──────────────────────  Gripper   signal

  Uno GND ────────┐
                  ├─────────────  every servo's ground  (brown / black wire)
  SMPS  −V / COM ─┘
  SMPS  +V  ────────────────────  every servo's power   (red wire)

  Uno USB socket ───────────────  laptop  (data + power for the Uno)
```

> **Only the signal wires go to the Uno's pins.** The servos' red wires go straight to the SMPS `+V`, never to the
> Uno's 5V pin: five servos draw far more current than the Uno can give, so it would keep resetting. Don't connect
> the SMPS `+V` to the Uno at all. The SMPS `−V`/COM **must** connect to an Uno `GND` pin, or the signal wires don't
> work. A 470–1000 µF capacitor across the SMPS `+V` and `−V` helps too.
>
> The SMPS's other side is mains electricity: keep its screw terminals covered and have an adult check that wiring.

## 2. Upload the Arduino sketch

1. Open `robotic_arm/robotic_arm.ino` in the Arduino IDE. `Servo.h` comes with the IDE, so there's nothing to install.
2. Pick your board and port under **Tools**, then click **Upload**.
3. Test the arm by hand first: open **Tools → Serial Monitor**, set it to **115200 baud**, and type
   `<90,90,90,90,55>`. All five servos should move there. `?` shows where each servo is, and `H` sends the arm home.
4. **Close the Serial Monitor** afterwards. Only one program can use the port, and the Python program needs it.

Before plugging in the arm itself, set the safe angle range of each joint at the top of the sketch:

```cpp
const int MIN_ANGLE[NUM_SERVOS]  = {  10,  30,  30,   0,  20 };  // Base, Shoulder, Elbow, Wrist, Gripper
const int MAX_ANGLE[NUM_SERVOS]  = { 170, 150, 150, 180,  90 };
const int HOME_ANGLE[NUM_SERVOS] = {  90,  90,  90,  90,  55 };
const float MAX_SPEED[NUM_SERVOS]= { 120,  90,  90, 180, 250 };  // degrees per second
```

The defaults are deliberately narrow. Widen them a little at a time, using the Serial Monitor. A servo pushing against
its arm's mechanical stop gets hot and can burn out. The Arduino never moves a servo outside these limits,
whatever it is sent. The Python program also reads them automatically, so you only change them here.

## 3. Connect the iPad camera to the laptop wirelessly

This is the only wireless link: the iPad sends its camera picture to the laptop over Wi-Fi. Put the iPad and the
laptop on **the same Wi-Fi network**, then pick **one** of these:

**A. Wi-Fi stream address (nothing to install on the laptop).** Use an iPad app that streams the camera over Wi-Fi
and shows you an address. DroidCam, for example, shows something like `http://192.168.1.23:4747/video`. Put that
address in the `CAMERA` setting at the top of `hand_tracker.py` (keep the quotes):

```python
CAMERA = "http://192.168.1.23:4747/video"
```

**B. iPad as a wireless webcam.** Install a webcam app on the iPad and its companion program on the laptop, for
example *Camo*, *Iriun Webcam* or *DroidCam*. They connect over Wi-Fi and the iPad then appears as a normal webcam.
To find its number, run:

```
python hand_tracker.py --list-cameras
```

and put that number in the setting, e.g. `CAMERA = "1"`.

Tips: a plain background and good light make tracking much steadier. Stand the iPad so your whole hand fits in the
picture with some space around it.

## 4. Run the OpenCV program in VS Code

You don't need to type anything in a terminal. See [`START HERE.txt`](START%20HERE.txt) for the click-by-click version.

1. In VS Code, choose **File → Open Folder…** and pick this project folder. When asked whether you trust the authors,
   click **Yes**, or the run shortcut stays switched off.
2. Open `hand_tracker/hand_tracker.py` and put your iPad's address in the `CAMERA` line near the top (line 21).
3. Press **⇧⌘B** (Windows: **Ctrl+Shift+B**), or choose **Terminal → Run Build Task…**.

The first run installs OpenCV, MediaPipe and pySerial by itself into a private `.venv` folder inside `hand_tracker`.
That takes a few minutes, once. It also downloads the 8 MB hand-tracking model. After that it starts in seconds.
It needs Python 3.9 or newer. A Mac offers to install it the first time (a "command line developer tools" prompt),
or you can install Python 3.12 from [python.org](https://www.python.org/downloads/).

**Terminal → Run Task…** also offers *Preview only (no Arduino)* and *Find camera numbers*. If the Uno isn't found,
set `ARDUINO_PORT` near the top of `hand_tracker.py` to the port the Arduino IDE shows under **Tools → Port**, e.g.
`"/dev/cu.usbmodem1101"` (Windows: `"COM3"`).

Prefer a terminal? `python3 hand_tracker/hand_tracker.py` does the same, and options such as `--source 1`,
`--port COM3` or `--no-serial` override the settings. `pip install -r hand_tracker/requirements.txt` installs the
packages yourself, if you'd rather manage them.

| Key (in the video window) | Does |
|---|---|
| `space` | Pause / resume. The arm freezes where it is |
| `h` | Send the arm HOME and pause |
| `m` | Mirror the picture on / off |
| `q` or `Esc` | Quit. The arm goes HOME |

If your hand leaves the picture, the arm holds still until it comes back.

## 5. Tuning

All of these are near the top of `hand_tracker.py`:

- **A joint moves the wrong way?** Set its entry in `INVERT = [False, False, False, False, False]` to `True`.
- **Need to move your hand too far, or not far enough?** The bottom of the window shows the numbers your hand is
  producing: `x`, `y`, `size`, `tilt` and `pinch`. Move your hand through a comfortable range, note the smallest
  and largest values, and put them in `X_RANGE`, `Y_RANGE`, `SIZE_RANGE`, `TILT_RANGE` and `PINCH_RANGE`.
- **Too jittery?** Lower `SMOOTHING` (e.g. `0.2`) in Python, or `MAX_SPEED` in the sketch.
- **Too sluggish?** Raise `SMOOTHING` (up to `1.0`, which means no smoothing).

## Troubleshooting

| Problem | Fix |
|---|---|
| Servos twitch, or the Arduino keeps restarting | Power the servos from their own supply, and connect its `−` to Arduino `GND` (see wiring) |
| `No Arduino found` | Pass `--port` with the port the Arduino IDE shows under Tools → Port. Close the Serial Monitor |
| `Could not open COMx` / port busy | Close the Arduino IDE Serial Monitor (or anything else using the port) |
| `Could not open camera source` | Run `--list-cameras`. Check the address in the iPad app. Same Wi-Fi network? Is the webcam app open on the iPad? |
| No cameras found on a Mac | System Settings → Privacy & Security → Camera → allow your Terminal app |
| Arm lags behind your hand | Use the USB webcam option instead of Wi-Fi, improve the lighting, lower the resolution in the iPad app |
| `Could not install OpenCV and MediaPipe` | Check the internet connection, or install Python 3.12 from python.org and run again. Intel Macs need Python 3.9–3.12 |
| `The function is not implemented` when the window opens | Two OpenCV packages are clashing in a Python you set up yourself: `pip uninstall -y opencv-python opencv-python-headless`, or delete the `hand_tracker/.venv` folder and run again |
| Linux: `libEGL.so.1: cannot open shared object file` | `sudo apt install libegl1 libgles2` |
| Model download fails | Download [hand_landmarker.task](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task) in a browser and put it in the `hand_tracker` folder |

## How the pieces talk

The computer sends one short line of text per update, up to 30 times a second. It holds the five angles in degrees:

```
<90,120,75,100,40>
```

The sketch checks the line, clamps every angle to that joint's limits, and moves each servo toward its new angle
no faster than its `MAX_SPEED`. That keeps the motion smooth even when the camera skips a frame. On start-up the sketch
prints `READY` and its `LIMITS`, which the Python program reads.

### Adding a sixth servo

In the sketch, set `NUM_SERVOS` to 6 and add a sixth entry to `SERVO_PINS`, `MIN_ANGLE`, `MAX_ANGLE`, `HOME_ANGLE`,
`MAX_SPEED` and `JOINT_NAMES`. In `hand_tracker.py`, add a sixth entry to `JOINT_NAMES`, `JOINT_HINTS`,
`DEFAULT_LIMITS`, `HOME_ANGLES` and `INVERT`, and return a sixth 0–1 value from `hand_to_controls()`. That value
can come from any of the 21 hand points MediaPipe finds.
