#!/usr/bin/env python3
"""
Hand-Controlled Robotic Arm (laptop side)

Watches your hand through the iPad camera with OpenCV, finds 21 points on it
with MediaPipe, and sends servo angles to the Arduino Uno over its USB cable.

To run it: open the Robotic_Arm folder in VS Code and press Shift+Cmd+B
(Windows: Ctrl+Shift+B). The first run installs OpenCV and MediaPipe by
itself, which takes a few minutes. Keys in the video window:
    q quit    space pause    h home    m mirror
"""

# ---------------------------------------------------------------------------
# YOUR SETTINGS
# ---------------------------------------------------------------------------

# Where the picture comes from. Your iPad over Wi-Fi: paste the address your
# iPad camera app shows, between the quotes, e.g. "http://192.168.1.23:4747/video".
# iPad used as a webcam (or the laptop's own camera): a number, "0", "1" or "2".
CAMERA = "0"

# The Uno's USB port. None = find it automatically. Or set it yourself, e.g.
# "/dev/cu.usbmodem1101" on a Mac or "COM3" on Windows (the Arduino IDE shows
# it under Tools > Port).
ARDUINO_PORT = None


# ---------------------------------------------------------------------------
# First-run setup: installs OpenCV, MediaPipe and pySerial by itself
# ---------------------------------------------------------------------------

import importlib
import importlib.util
import os
import shutil
import signal
import subprocess
import sys

PACKAGES = ["mediapipe", "opencv-contrib-python", "pyserial"]
SETUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv")


def packages_installed():
    return all(importlib.util.find_spec(name) for name in ("cv2", "mediapipe", "serial"))


def setup_then_run():
    """If OpenCV and MediaPipe aren't installed, puts them in a private Python
    environment (the hidden .venv folder next to this file) and runs this
    program inside it. Nothing outside this folder is changed."""
    if packages_installed():
        return
    if sys.version_info < (3, 9):
        sys.exit("This program needs Python 3.9 or newer. Install Python 3.12 from "
                 "https://www.python.org/downloads/ and run it again.")

    inside = os.path.realpath(sys.prefix) == os.path.realpath(SETUP_DIR)
    if inside:
        python = sys.executable
    elif os.name == "nt":
        python = os.path.join(SETUP_DIR, "Scripts", "python.exe")
    else:
        python = os.path.join(SETUP_DIR, "bin", "python")
    finished = os.path.join(SETUP_DIR, "setup-finished")

    if inside or not os.path.exists(finished):
        print("First run: installing OpenCV and MediaPipe. This takes a few minutes, only once...\n")
        try:
            if not os.path.exists(python):
                subprocess.check_call([sys.executable, "-m", "venv", SETUP_DIR])
            subprocess.call([python, "-m", "pip", "install", "-q", "--upgrade", "pip"])
            subprocess.check_call([python, "-m", "pip", "install", "--disable-pip-version-check", *PACKAGES])
        except (OSError, subprocess.CalledProcessError):
            if not inside:
                shutil.rmtree(SETUP_DIR, ignore_errors=True)   # start clean next time
            sys.exit("\nCould not install OpenCV and MediaPipe (see the messages above).\n"
                     "Check the internet connection. If it still fails, your Python version doesn't\n"
                     "suit MediaPipe: install Python 3.12 from https://www.python.org/downloads/\n"
                     "and run this again.")
        open(finished, "w").close()
        print("\nSetup finished.\n")

    if inside:
        importlib.invalidate_caches()
        return
    program = subprocess.Popen([python, os.path.abspath(__file__), *sys.argv[1:]])
    while True:
        try:
            sys.exit(program.wait())
        except KeyboardInterrupt:
            # Ctrl+C normally reaches the program too, which then sends the arm
            # home and stops. If it hasn't stopped after 3 seconds, pass it on.
            try:
                program.wait(timeout=3)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    program.terminate()
                else:
                    program.send_signal(signal.SIGINT)
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    setup_then_run()


# ---------------------------------------------------------------------------
# The program
# ---------------------------------------------------------------------------

import argparse  # noqa: E402  (these come after the setup above on purpose)
import math  # noqa: E402
import ssl  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import urllib.request  # noqa: E402

import cv2  # noqa: E402
import mediapipe as mp  # noqa: E402
import serial  # noqa: E402
from mediapipe.tasks.python import BaseOptions, vision  # noqa: E402
from serial.tools import list_ports  # noqa: E402


# ---------------------------------------------------------------------------
# Settings you may want to tune
# ---------------------------------------------------------------------------

JOINT_NAMES = ["Base", "Shoulder", "Elbow", "Wrist", "Gripper"]
JOINT_HINTS = ["hand left/right", "hand up/down", "hand near/far", "tilt hand", "pinch"]

# Angle limits used until the Arduino reports its own (and in --no-serial mode).
# The real limits live in robotic_arm.ino: change them there.
DEFAULT_LIMITS = [(10, 170), (30, 150), (30, 150), (0, 180), (20, 90)]
HOME_ANGLES = [90, 90, 90, 90, 55]

# If a joint moves the opposite way to your hand, set it to True.
INVERT = [False, False, False, False, False]

# How far you move your hand for the full range of each joint. The numbers you
# are producing are shown at the bottom of the video window: watch them while
# you move, then put your own comfortable min and max here.
X_RANGE = (0.20, 0.80)       # palm position across the picture (0 = left edge, 1 = right edge)
Y_RANGE = (0.20, 0.80)       # palm position down the picture   (0 = top,       1 = bottom)
SIZE_RANGE = (0.12, 0.30)    # hand size = wrist-to-middle-knuckle length / picture height
TILT_RANGE = (-50.0, 50.0)   # hand tilt in degrees (0 = fingers pointing straight up)
PINCH_RANGE = (0.20, 0.90)   # thumb-tip to index-tip gap / hand size

SMOOTHING = 0.35             # 0-1: lower is smoother but reacts more slowly
SEND_RATE_HZ = 30            # most packets per second sent to the Arduino
MAX_DISPLAY_WIDTH = 1280     # big camera pictures are shrunk to this width

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/latest/hand_landmarker.task")
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")

# Pairs of hand points to join with lines when drawing the hand.
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),            # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),            # index finger
    (5, 9), (9, 10), (10, 11), (11, 12),       # middle finger
    (9, 13), (13, 14), (14, 15), (15, 16),     # ring finger
    (13, 17), (17, 18), (18, 19), (19, 20),    # little finger
    (0, 17),                                   # bottom of the palm
]
WRIST, THUMB_TIP, INDEX_TIP, MIDDLE_KNUCKLE = 0, 4, 8, 9
PALM_POINTS = (0, 5, 9, 13, 17)

WINDOW_NAME = "Robotic Arm Hand Tracker"


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------

class CameraStream:
    """Reads frames on a background thread and keeps only the newest one.

    Wi-Fi cameras (like an iPad streaming over the network) buffer frames;
    without this the arm would lag further and further behind your hand.
    """

    def __init__(self, source):
        self.source = source
        self.is_file = isinstance(source, str) and os.path.isfile(source)
        self.is_network = isinstance(source, str) and not self.is_file
        self.capture = self._open()
        if not self.capture.isOpened():
            raise RuntimeError(f"Could not open camera source: {source!r}")
        self.frame_delay = 0.0
        if self.is_file:
            fps = self.capture.get(cv2.CAP_PROP_FPS) or 30
            self.frame_delay = 1.0 / fps
        self.lock = threading.Lock()
        self.frame = None
        self.frame_id = 0
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _open(self):
        capture = cv2.VideoCapture(self.source)
        if self.is_network:
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return capture

    def _run(self):
        failures = 0
        while self.running:
            ok, frame = self.capture.read()
            if not ok:
                failures += 1
                if failures == 1 and not self.is_file:
                    print("Camera stopped sending pictures, reconnecting...")
                time.sleep(0.5 if not self.is_file else 0)
                self.capture.release()
                self.capture = self._open()      # a video file simply starts again
                continue
            if failures and not self.is_file:
                print("Camera is back.")
            failures = 0
            with self.lock:
                self.frame = frame
                self.frame_id += 1
            if self.frame_delay:
                time.sleep(self.frame_delay)

    def latest(self):
        with self.lock:
            return self.frame_id, self.frame

    def close(self):
        self.running = False
        self.thread.join(timeout=2)
        if not self.thread.is_alive():   # a stuck network read would crash on release
            self.capture.release()


def parse_source(text):
    return int(text) if text.strip().isdigit() else text


def list_cameras(max_index=6):
    print("Checking camera numbers (an iPad webcam app usually shows up as 1 or 2)...")
    try:   # hide OpenCV's warnings about camera numbers that don't exist
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_SILENT)
    except AttributeError:
        pass
    found = False
    for index in range(max_index):
        capture = cv2.VideoCapture(index)
        ok, frame = capture.read() if capture.isOpened() else (False, None)
        capture.release()
        if ok and frame is not None:
            height, width = frame.shape[:2]
            print(f"  --source {index}   works ({width}x{height})")
            found = True
    if not found:
        print("  No cameras found. On a Mac, allow camera access for your Terminal app in\n"
              "  System Settings > Privacy & Security > Camera.")


# ---------------------------------------------------------------------------
# Arduino
# ---------------------------------------------------------------------------

class ArmLink:
    """Sends angles to the Arduino and listens for its replies."""

    def __init__(self, port, baud):
        self.port = port
        self.serial = serial.Serial(port, baud, timeout=0, write_timeout=1)
        self.limits = None
        self.incoming = b""

    def wait_until_ready(self, timeout=4.0):
        # Opening the port restarts most Arduinos, which then print READY and
        # LIMITS. If nothing arrives (some boards don't restart) we ask for LIMITS.
        start = time.monotonic()
        asked = False
        while time.monotonic() - start < timeout:
            self.poll()
            if self.limits:
                return True
            if not asked and time.monotonic() - start > timeout - 1.5:
                self.serial.write(b"L")
                asked = True
            time.sleep(0.05)
        return False

    def poll(self):
        waiting = self.serial.in_waiting
        if not waiting:
            return
        self.incoming += self.serial.read(waiting)
        while b"\n" in self.incoming:
            raw, self.incoming = self.incoming.split(b"\n", 1)
            line = raw.decode("ascii", errors="replace").strip()
            if line.startswith("LIMITS"):
                self._read_limits(line)
            elif line and line != "READY":
                print(f"Arduino: {line}")

    def _read_limits(self, line):
        try:
            pairs = [part.split(":") for part in line.split(None, 1)[1].split(",")]
            limits = [(int(low), int(high)) for low, high in pairs]
        except (IndexError, ValueError):
            print(f"Arduino sent limits I could not read: {line!r}")
            return
        if len(limits) != len(JOINT_NAMES):
            print(f"The Arduino drives {len(limits)} servos but this program drives "
                  f"{len(JOINT_NAMES)}. Make NUM_SERVOS match.")
            return
        self.limits = limits

    def send_angles(self, angles):
        self.serial.write(("<" + ",".join(str(a) for a in angles) + ">\n").encode("ascii"))

    def home(self):
        self.serial.write(b"H")

    def close(self):
        try:
            self.serial.flush()
        finally:
            self.serial.close()


def find_arduino_port():
    hints = ("arduino", "usbmodem", "usbserial", "ttyacm", "ttyusb",
             "ch340", "ch341", "ch910", "wch", "cp210", "ftdi")
    ports = list(list_ports.comports())
    for port in ports:
        text = " ".join(str(v) for v in (port.device, port.description,
                                         port.manufacturer, port.hwid)).lower()
        if any(hint in text for hint in hints):
            return port.device, ports
    return None, ports


def connect_arduino(port, baud):
    try:
        link = ArmLink(port, baud)
    except serial.SerialException as error:
        print(f"Could not open {port}: {error}")
        print("Close the Arduino IDE Serial Monitor (only one program can use the port).")
        return None
    print(f"Connecting to the Arduino on {port}...")
    if link.wait_until_ready():
        print("Arduino ready. Limits:",
              ", ".join(f"{n} {lo}-{hi}" for n, (lo, hi) in zip(JOINT_NAMES, link.limits)))
    else:
        print("The Arduino didn't answer. Is robotic_arm.ino uploaded and the baud rate "
              "115200? Sending anyway with the default limits.")
    return link


# ---------------------------------------------------------------------------
# Hand tracking
# ---------------------------------------------------------------------------

def ensure_model(path):
    if os.path.exists(path) and os.path.getsize(path) > 1_000_000:
        return
    print("Downloading the hand-tracking model (about 8 MB, only needed once)...")
    contexts = [ssl.create_default_context()]
    try:
        import certifi   # installed with mediapipe; fixes "certificate verify failed" on Macs
        contexts.append(ssl.create_default_context(cafile=certifi.where()))
    except ImportError:
        pass
    temporary = path + ".part"
    error = None
    for context in contexts:
        try:
            with urllib.request.urlopen(MODEL_URL, context=context, timeout=60) as response, \
                    open(temporary, "wb") as file:
                shutil.copyfileobj(response, file)
            os.replace(temporary, path)
            return
        except Exception as problem:   # try the next certificate store
            error = problem
    if os.path.exists(temporary):
        os.remove(temporary)
    sys.exit(f"Could not download the model ({error}).\n"
             f"Download it in your browser from\n  {MODEL_URL}\nand save it as\n  {path}")


def create_detector(model_path):
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return vision.HandLandmarker.create_from_options(options)


def measure_hand(landmarks, width, height):
    """Turns the 21 hand points into the five numbers that drive the arm."""
    points = [(p.x * width, p.y * height) for p in landmarks]
    wrist, knuckle = points[WRIST], points[MIDDLE_KNUCKLE]
    hand_length = max(math.dist(wrist, knuckle), 1e-6)
    return {
        "x": sum(points[i][0] for i in PALM_POINTS) / len(PALM_POINTS) / width,
        "y": sum(points[i][1] for i in PALM_POINTS) / len(PALM_POINTS) / height,
        "size": hand_length / height,
        # 0 when the fingers point straight up, positive when tilted to the right
        "tilt": math.degrees(math.atan2(knuckle[0] - wrist[0], wrist[1] - knuckle[1])),
        "pinch": math.dist(points[THUMB_TIP], points[INDEX_TIP]) / hand_length,
    }


def to_fraction(value, value_range):
    low, high = value_range
    return min(1.0, max(0.0, (value - low) / (high - low)))


def hand_to_controls(m):
    """Each control is 0-1: where that joint should be inside its angle limits."""
    return [
        to_fraction(m["x"], X_RANGE),             # Base:     hand to the right = 1
        1.0 - to_fraction(m["y"], Y_RANGE),       # Shoulder: hand up = 1
        to_fraction(m["size"], SIZE_RANGE),       # Elbow:    hand close to camera = 1
        to_fraction(m["tilt"], TILT_RANGE),       # Wrist:    tilted right = 1
        to_fraction(m["pinch"], PINCH_RANGE),     # Gripper:  fingers apart = 1
    ]


def controls_to_angles(controls, limits):
    angles = []
    for fraction, (low, high), invert in zip(controls, limits, INVERT):
        if invert:
            fraction = 1.0 - fraction
        angles.append(int(round(low + fraction * (high - low))))
    return angles


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

WHITE, GREEN, ORANGE, RED, GREY = (255, 255, 255), (80, 220, 80), (0, 165, 255), (60, 60, 255), (150, 150, 150)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def text(frame, message, x, y, color=WHITE, scale=0.5, thickness=1):
    cv2.putText(frame, message, (x + 1, y + 1), FONT, scale, (0, 0, 0), thickness, cv2.LINE_AA)  # shadow
    cv2.putText(frame, message, (x, y), FONT, scale, color, thickness, cv2.LINE_AA)


def draw_hand(frame, landmarks):
    height, width = frame.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in landmarks]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, points[a], points[b], GREEN, 2, cv2.LINE_AA)
    for point in points:
        cv2.circle(frame, point, 4, WHITE, -1, cv2.LINE_AA)
    cv2.line(frame, points[THUMB_TIP], points[INDEX_TIP], ORANGE, 2, cv2.LINE_AA)


def text_width(message, scale=0.5):
    return cv2.getTextSize(message, FONT, scale, 1)[0][0]


def draw_panel(frame, angles, limits, measures, status, status_color, paused, fps):
    height, width = frame.shape[:2]
    # Column positions come from real text widths, so they line up with any OpenCV font.
    x1, y1, bar_w = 10, 10, 90
    angle_x = x1 + 8 + max(text_width(n) for n in JOINT_NAMES) + 12
    bar_x = angle_x + text_width("180") + 10
    hint_x = bar_x + bar_w + 8
    x2 = min(width - 1, hint_x + max(text_width(h, 0.4) for h in JOINT_HINTS) + 8)
    y2 = min(height - 1, y1 + 14 + 24 * len(angles))
    region = frame[y1:y2, x1:x2]
    region //= 3                                   # darken the box behind the text

    for i, (name, hint, angle, (low, high)) in enumerate(zip(JOINT_NAMES, JOINT_HINTS, angles, limits)):
        y = y1 + 22 + 24 * i
        text(frame, name, x1 + 8, y)
        text(frame, str(angle), angle_x + text_width("180") - text_width(str(angle)), y)
        fraction = (angle - low) / max(high - low, 1)
        cv2.rectangle(frame, (bar_x, y - 10), (bar_x + bar_w, y), GREY, 1)
        cv2.rectangle(frame, (bar_x, y - 10), (bar_x + int(bar_w * fraction), y), GREEN, -1)
        text(frame, hint, hint_x, y, GREY, 0.4)

    lines = []
    if measures:
        lines.append((f"x {measures['x']:.2f}  y {measures['y']:.2f}  size {measures['size']:.2f}  "
                      f"tilt {round(measures['tilt']):+d}  pinch {measures['pinch']:.2f}", WHITE))
    lines.append((status, status_color))
    if paused:
        lines.append(("PAUSED - press space to resume", RED))
    lines.append((f"q quit | space pause | h home | m mirror      {fps:4.1f} fps", GREY))
    for i, (message, color) in enumerate(reversed(lines)):
        text(frame, message, 10, height - 12 - 22 * i, color)


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------

def parse_arguments():
    parser = argparse.ArgumentParser(description="Control a servo robotic arm with your hand.")
    parser.add_argument("--source", default=CAMERA,
                        help="camera number (0, 1, 2...) or stream address such as "
                             "http://192.168.1.23:4747/video (default: CAMERA setting)")
    parser.add_argument("--port", default=ARDUINO_PORT,
                        help="Arduino serial port, e.g. COM3 or /dev/cu.usbmodem1101 "
                             "(default: ARDUINO_PORT setting, else found automatically)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--no-serial", action="store_true", help="don't talk to an Arduino")
    parser.add_argument("--mirror", action=argparse.BooleanOptionalAction, default=True,
                        help="flip the picture like a mirror (default: on)")
    parser.add_argument("--no-window", action="store_true",
                        help="don't show video, print the angles instead")
    parser.add_argument("--model", default=MODEL_PATH, help="path to hand_landmarker.task")
    parser.add_argument("--list-cameras", action="store_true", help="list working camera numbers")
    return parser.parse_args()


def main():
    args = parse_arguments()
    if args.list_cameras:
        list_cameras()
        return

    ensure_model(args.model)
    detector = create_detector(args.model)

    link = None
    if not args.no_serial:
        port = args.port
        if not port:
            port, ports = find_arduino_port()
            if not port:
                print("No Arduino found. Ports I can see:",
                      ", ".join(p.device for p in ports) or "none")
                print("Set ARDUINO_PORT at the top of this file (or use --port). Running in preview mode for now.")
        if port:
            link = connect_arduino(port, args.baud)
    limits = link.limits if link and link.limits else DEFAULT_LIMITS

    try:
        camera = CameraStream(parse_source(args.source))
    except RuntimeError as error:
        print(error)
        print("Check the CAMERA setting at the top of this file: open that address in your\n"
              "web browser to test it, and make sure the iPad and laptop are on the same Wi-Fi.")
        if link:
            link.close()
        return

    show_window = not args.no_window
    window_shown = False

    mirror = args.mirror
    paused = False
    smoothed = None
    angles = [min(max(h, lo), hi) for h, (lo, hi) in zip(HOME_ANGLES, limits)]
    last_sent, last_send_time = None, 0.0
    last_frame_id, last_timestamp = 0, 0
    fps, last_frame_time, last_print_time = 0.0, time.monotonic(), 0.0
    if link:
        status, status_color = f"Arduino connected on {link.port}", GREEN
    else:
        status, status_color = "PREVIEW ONLY - no Arduino connected", ORANGE

    print("Tracking started. Show your hand to the camera."
          + (" Press q in the video window to quit." if show_window else " Ctrl+C to quit."))
    try:
        while True:
            frame_id, frame = camera.latest()
            if frame_id != last_frame_id and frame is not None:
                last_frame_id = frame_id
                if frame.shape[1] > MAX_DISPLAY_WIDTH:
                    scale = MAX_DISPLAY_WIDTH / frame.shape[1]
                    frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                if mirror:
                    frame = cv2.flip(frame, 1)

                # MediaPipe needs RGB pictures and ever-increasing timestamps.
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                last_timestamp = max(last_timestamp + 1, int(time.monotonic() * 1000))
                result = detector.detect_for_video(image, last_timestamp)

                measures = None
                if result.hand_landmarks:
                    landmarks = result.hand_landmarks[0]
                    height, width = frame.shape[:2]
                    measures = measure_hand(landmarks, width, height)
                    controls = hand_to_controls(measures)
                    if smoothed is None:
                        smoothed = controls
                    else:
                        smoothed = [s + SMOOTHING * (c - s) for s, c in zip(smoothed, controls)]
                    angles = controls_to_angles(smoothed, limits)
                    draw_hand(frame, landmarks)

                    now = time.monotonic()
                    due = now - last_send_time >= 1.0 / SEND_RATE_HZ
                    changed = angles != last_sent or now - last_send_time > 0.5
                    if link and not paused and due and changed:
                        try:
                            link.send_angles(angles)
                            last_sent, last_send_time = angles, now
                        except serial.SerialException as error:
                            print(f"Lost the Arduino: {error}")
                            link = None
                            status, status_color = "Arduino disconnected - preview only", RED

                now = time.monotonic()
                fps = 0.9 * fps + 0.1 / max(now - last_frame_time, 1e-6)
                last_frame_time = now

                if show_window:
                    if not measures:
                        text(frame, "Show your hand to the camera", 20, frame.shape[0] // 2, ORANGE, 0.8, 2)
                    draw_panel(frame, angles, limits, measures, status, status_color, paused, fps)
                    cv2.imshow(WINDOW_NAME, frame)
                    window_shown = True
                elif now - last_print_time > 0.5:
                    last_print_time = now
                    if measures:
                        print("  ".join(f"{n} {a:>3}" for n, a in zip(JOINT_NAMES, angles))
                              + f"   ({fps:.0f} fps)")
                    else:
                        print(f"no hand   ({fps:.0f} fps)")

            if link:
                try:
                    link.poll()
                except serial.SerialException:
                    pass

            if show_window:
                key = cv2.waitKey(1) & 0xFF
                window_closed = window_shown and cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1
                if key in (ord("q"), 27) or window_closed:
                    break
                if key == ord(" "):
                    paused = not paused
                elif key == ord("m"):
                    mirror = not mirror
                elif key == ord("h"):
                    paused = True
                    angles = [min(max(h, lo), hi) for h, (lo, hi) in zip(HOME_ANGLES, limits)]
                    if link:
                        link.home()
            else:
                time.sleep(0.005)
    except KeyboardInterrupt:
        pass
    finally:
        print("Stopping: sending the arm HOME.")
        if link:
            try:
                link.home()
                time.sleep(0.1)
                link.close()
            except serial.SerialException:
                pass
        camera.close()
        detector.close()
        if show_window:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
