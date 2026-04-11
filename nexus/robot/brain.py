"""
NEXUS Robot Brain — Runs on Raspberry Pi.

This is the software that goes inside the physical robot.
It connects the Raspberry Pi (AI brain) to the Arduino (body/motors)
and gives NEXUS physical eyes, ears, mouth, and movement.

Architecture:
    Raspberry Pi 4/5  ← runs NEXUS (Ollama + all AI code)
         │
         ├── Camera (Pi Camera Module 3) → OpenCV vision
         ├── Microphone (USB) → Speech recognition (Whisper)
         ├── Speaker → pyttsx3 TTS voice
         ├── USB Serial ──────────────────────────────────┐
         │                                                │
    Arduino Mega/Uno                                     │
         ├── Motor driver (L298N)                        │
         ├── Servo controller (18 servos for arm/head)   │
         ├── Ultrasonic sensors (HC-SR04 x4)             │
         ├── IR sensors                                  │
         ├── IMU (MPU-6050 gyroscope/accelerometer)      │
         └── Battery management (18650 Li-Ion)           │
                                                         ▼
                                               nexus/robot/arduino_comm.py
"""

import asyncio
import os
import threading
from typing import Optional, Callable, Dict, Any


class RobotBrain:
    """
    The central robot control system.
    Connects NEXUS AI to physical hardware via:
    - Vision (camera)
    - Voice (microphone + speaker)
    - Movement (motors via Arduino)
    - Sensing (ultrasonic, IR, IMU)
    """

    def __init__(self, engine=None):
        self.engine = engine
        self._running = False

        # Sub-systems (initialized lazily)
        self.vision: Optional["VisionSystem"] = None
        self.voice_in: Optional["SpeechListener"] = None
        self.motion: Optional["MotionController"] = None
        self.arduino: Optional["ArduinoComm"] = None

    async def start(self):
        """Initialize all robot subsystems."""
        self._running = True

        from nexus.robot.vision import VisionSystem
        from nexus.robot.speech_input import SpeechListener
        from nexus.robot.motion import MotionController
        from nexus.robot.arduino_comm import ArduinoComm

        # Vision
        try:
            self.vision = VisionSystem()
            await self.vision.start()
            print("[Robot] Vision: online")
        except Exception as e:
            print(f"[Robot] Vision: unavailable ({e})")

        # Arduino serial
        try:
            self.arduino = ArduinoComm()
            await self.arduino.connect()
            print(f"[Robot] Arduino: connected on {self.arduino.port}")
        except Exception as e:
            print(f"[Robot] Arduino: unavailable ({e})")

        # Motion
        self.motion = MotionController(arduino=self.arduino)

        # Voice input (wake word: "Hey NEXUS")
        try:
            self.voice_in = SpeechListener(
                wake_word="nexus",
                on_command=self._handle_voice_command,
            )
            self.voice_in.start()
            print("[Robot] Voice input: online")
        except Exception as e:
            print(f"[Robot] Voice input: unavailable ({e})")

        # Start autonomous robot loop
        asyncio.create_task(self._robot_loop())
        print("[Robot] Brain online. Say 'Hey NEXUS' to interact.")

    async def _robot_loop(self):
        """Main robot perception-action loop."""
        while self._running:
            try:
                # 1. Check for obstacles
                if self.arduino:
                    distances = await self.arduino.get_distances()
                    if distances.get("front", 999) < 30:  # cm
                        await self.motion.avoid_obstacle()

                # 2. Periodic vision check
                if self.vision and self.vision.is_running:
                    frame_data = await self.vision.describe_scene()
                    if frame_data:
                        # Store visual context in NEXUS memory
                        if self.engine:
                            self.engine.working_memory.add_context(
                                f"[Vision] {frame_data}"
                            )

                await asyncio.sleep(0.5)
            except Exception:
                await asyncio.sleep(1)

    async def _handle_voice_command(self, text: str):
        """Process a voice command through NEXUS and respond."""
        if not text or not self.engine:
            return

        print(f"[Voice] Heard: {text}")

        # Process through NEXUS
        response = await self.engine.chat_once(text)

        # Speak response
        from nexus.personality.voice import VoiceEngine
        tts = VoiceEngine(enabled=True)
        await tts.speak_sync(response)

        # Check for movement commands
        await self._check_movement_commands(text, response)

    async def _check_movement_commands(self, text: str, response: str):
        """Extract and execute movement commands from text."""
        if not self.motion:
            return
        text_lower = text.lower()
        if "move forward" in text_lower or "go forward" in text_lower:
            await self.motion.forward(speed=150, duration=1.0)
        elif "move back" in text_lower or "go back" in text_lower:
            await self.motion.backward(speed=150, duration=1.0)
        elif "turn left" in text_lower:
            await self.motion.turn_left(duration=0.5)
        elif "turn right" in text_lower:
            await self.motion.turn_right(duration=0.5)
        elif "stop" in text_lower:
            await self.motion.stop()
        elif "wave" in text_lower or "hello" in text_lower:
            await self.motion.wave()

    async def stop(self):
        self._running = False
        if self.motion:
            await self.motion.stop()
        if self.vision:
            await self.vision.stop()
        if self.voice_in:
            self.voice_in.stop()
        if self.arduino:
            await self.arduino.disconnect()
