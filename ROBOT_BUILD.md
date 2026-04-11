# NEXUS Robot Build Guide

## What You're Building

A physical humanoid/wheeled robot with:
- AI brain (Raspberry Pi running NEXUS)
- Physical body (Arduino controlling motors/servos)
- Eyes (camera + object detection)
- Ears (microphone + Whisper speech recognition)
- Voice (speaker + TTS)
- Movement (wheels or legs)
- Arms (servo-controlled, 9-DOF each)

---

## Parts List

### Brain (Raspberry Pi)
| Part | Price | Link search |
|------|-------|-------------|
| Raspberry Pi 5 (8GB) | ~$80 | "Raspberry Pi 5 8GB" |
| Pi 5 active cooler | ~$5 | "Raspberry Pi 5 cooler" |
| 64GB MicroSD (A2 rated) | ~$12 | "Samsung 64GB A2 microSD" |
| Pi Camera Module 3 | ~$25 | "Raspberry Pi Camera Module 3" |
| USB Microphone | ~$15 | "USB mini microphone" |
| USB Speaker (or 3.5mm) | ~$12 | "small USB speaker" |
| 5V 5A USB-C Power Bank | ~$30 | "20000mAh USB-C PD power bank" |

### Body (Arduino)
| Part | Price | Link search |
|------|-------|-------------|
| Arduino Mega 2560 | ~$10 | "Arduino Mega 2560" |
| L298N Motor Driver | ~$4 | "L298N dual H-bridge" |
| PCA9685 Servo Driver | ~$7 | "PCA9685 16ch servo driver" |
| HC-SR04 Ultrasonic x4 | ~$8 | "HC-SR04 ultrasonic sensor" |
| MPU-6050 IMU | ~$3 | "MPU-6050 gyroscope module" |
| RGB LED (WS2812B strip) | ~$5 | "WS2812B LED strip" |
| Piezo Buzzer | ~$2 | "active buzzer 5V" |

### Chassis
| Part | Price | Notes |
|------|-------|-------|
| 2WD robot chassis | ~$15 | Simple wheeled base |
| OR: 4WD chassis | ~$25 | More stable |
| OR: Humanoid frame | ~$80-200 | 3D printed or aluminum |
| DC gear motors x2 (or 4) | ~$12 | Included with most chassis kits |
| Wheels | ~$8 | Usually included |
| Caster wheel | ~$3 | Front/back balance |

### Servos (for arms/head)
| Part | Qty | Price | Notes |
|------|-----|-------|-------|
| MG996R Servo (metal gear) | 12 | ~$48 | Shoulders, elbows, wrists |
| SG90 Micro Servo | 6 | ~$12 | Fingers, head fine movement |

### Power
| Part | Price | Notes |
|------|-------|-------|
| 18650 Li-Ion batteries x4 | ~$20 | 3.7V → 14.8V in series |
| BMS protection board | ~$8 | Battery management |
| DC-DC step-down (12V→5V, 5A) | ~$8 | Power Pi from battery |
| DC-DC step-down (12V→6V) | ~$8 | Power servos |

### Total Cost
- **Minimal (wheeled, no arms):** ~$180
- **Full build (wheels + arms + head):** ~$350-450
- **Premium (humanoid):** ~$500-800

---

## Software Stack

```
Raspberry Pi 5
├── OS: Raspberry Pi OS (64-bit)
├── NEXUS AI (Ollama + llama3.2 or phi3)
├── Python 3.11
├── OpenCV (vision)
├── Whisper tiny (speech-to-text)
├── pyttsx3 / espeak (text-to-speech)
└── pyserial (Arduino communication)

Arduino Mega
├── Arduino IDE firmware (nexus_body.ino)
├── ArduinoJson library
└── Servo library
```

---

## Step-by-Step Build

### Step 1: Set Up Raspberry Pi

```bash
# Flash Raspberry Pi OS (64-bit) to SD card
# Enable SSH, set hostname to 'nexus'

# SSH in and install dependencies
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv git portaudio19-dev espeak ffmpeg

# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull phi3  # Use phi3 on Pi (lighter model)

# Clone NEXUS
git clone https://github.com/kiaan109/arduino ~/nexus
cd ~/nexus
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install pyserial opencv-python-headless openai-whisper SpeechRecognition pyaudio

# Start NEXUS robot mode
python robot_main.py
```

### Step 2: Wire the Arduino

```
Raspberry Pi GPIO/USB ──USB-A──► Arduino Mega USB port
                                  │
Arduino Mega pins ────────────────┤
  PWM pin 5  ──────────────────► L298N ENA (left motor speed)
  PWM pin 6  ──────────────────► L298N ENB (right motor speed)
  Pin 22,23  ──────────────────► L298N IN1,IN2 (left direction)
  Pin 24,25  ──────────────────► L298N IN3,IN4 (right direction)
  I2C (20,21)──────────────────► PCA9685 SDA,SCL (servos)
  Pins 8-13  ──────────────────► HC-SR04 ultrasonic sensors
  PWM 3,4,7  ──────────────────► RGB LED R,G,B
  Pin 28     ──────────────────► Buzzer

L298N Motor Driver ──────────────┤
  OUT1,OUT2  ──────────────────► Left motor
  OUT3,OUT4  ──────────────────► Right motor
  VCC        ──────────────────► 12V battery
  GND        ──────────────────► Common ground

PCA9685 ─────────────────────────┤
  V+ (6V)    ──────────────────► All servo power (red wires)
  Channels 0-15 ───────────────► Servo signal wires
```

### Step 3: Upload Arduino Firmware

1. Open Arduino IDE
2. Install libraries: `ArduinoJson` (v6), `Servo`
3. Open `arduino_firmware/nexus_body/nexus_body.ino`
4. Select board: Arduino Mega 2560
5. Upload

### Step 4: Run NEXUS on the Robot

```bash
# On Raspberry Pi:
cd ~/nexus
source venv/bin/activate

# Start robot mode (includes web server for remote access)
python robot_main.py --voice --web --model phi3

# Access from anywhere:
# http://nexus:8080  (local network)
# Or set up Tailscale for remote access
```

---

## Robot Capabilities

Once running, NEXUS robot can:

| Capability | How |
|-----------|-----|
| Recognize voice commands | Whisper STT, wake word "NEXUS" |
| Speak responses | pyttsx3/espeak TTS |
| Move autonomously | L298N motor driver |
| Avoid obstacles | HC-SR04 ultrasonic x4 |
| See and identify objects | OpenCV + MobileNet SSD |
| Wave and gesture | 18 servos |
| Show status via LEDs | WS2812B RGB |
| Control smart home | Home Assistant API |
| Learn from experience | Full NEXUS self-learning |
| Access from phone | Web interface on port 8080 |

---

## Future Upgrades

| Upgrade | Part | Cost |
|---------|------|------|
| Better vision | Intel RealSense depth camera | ~$150 |
| GPS location awareness | NEO-6M GPS module | ~$10 |
| Touch detection | Capacitive touch sensors | ~$15 |
| Stronger arms | Dynamixel servos | ~$300+ |
| Autonomous charging | IR dock sensor | ~$20 |
| LIDAR for mapping | RPLidar A1 | ~$100 |
| Face recognition | Add OpenCV face module | Free (software) |
