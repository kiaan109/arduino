"""
Arduino Communication — Serial protocol between Raspberry Pi and Arduino.

The Arduino handles all real-time hardware control:
  - Motor PWM signals
  - Servo positions
  - Sensor readings
  - LED control

This module sends commands and reads sensor data over USB serial.

Protocol (simple JSON over serial):
  Pi → Arduino:  {"cmd": "motor", "left": 150, "right": 150}
  Arduino → Pi:  {"type": "sensor", "front": 45, "left": 80, "right": 60}
"""

import asyncio
import json
import os
from typing import Optional, Dict, Any


class ArduinoComm:
    """
    Serial communication with the Arduino body controller.
    """

    def __init__(self, port: Optional[str] = None, baud: int = 115200):
        # Auto-detect port or use environment variable
        self.port = port or os.getenv("ARDUINO_PORT", "/dev/ttyUSB0")
        self.baud = baud
        self._serial = None
        self._reader_task = None
        self._sensor_cache: Dict[str, float] = {}
        self.connected = False

    async def connect(self):
        """Connect to Arduino via serial."""
        try:
            import serial  # pyserial
            self._serial = serial.Serial(self.port, self.baud, timeout=0.1)
            await asyncio.sleep(2)  # Arduino reset delay
            self.connected = True
            # Start reading sensor data
            self._reader_task = asyncio.create_task(self._read_loop())
        except Exception as e:
            raise ConnectionError(f"Cannot connect to Arduino at {self.port}: {e}")

    async def _read_loop(self):
        """Continuously read sensor data from Arduino."""
        while self.connected and self._serial:
            try:
                if self._serial.in_waiting > 0:
                    line = self._serial.readline().decode("utf-8", errors="replace").strip()
                    if line:
                        try:
                            data = json.loads(line)
                            if data.get("type") == "sensor":
                                self._sensor_cache.update(data)
                        except json.JSONDecodeError:
                            pass
                await asyncio.sleep(0.05)
            except Exception:
                await asyncio.sleep(0.1)

    async def send(self, command: Dict[str, Any]):
        """Send a command to Arduino."""
        if not self._serial or not self.connected:
            return
        try:
            msg = json.dumps(command) + "\n"
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, lambda: self._serial.write(msg.encode())
            )
        except Exception:
            pass

    async def get_distances(self) -> Dict[str, float]:
        """Get ultrasonic sensor readings (cm)."""
        return {
            "front": self._sensor_cache.get("front", 999),
            "left": self._sensor_cache.get("left", 999),
            "right": self._sensor_cache.get("right", 999),
            "back": self._sensor_cache.get("back", 999),
        }

    async def get_imu(self) -> Dict[str, float]:
        """Get IMU data (gyroscope, accelerometer)."""
        return {
            "pitch": self._sensor_cache.get("pitch", 0),
            "roll": self._sensor_cache.get("roll", 0),
            "yaw": self._sensor_cache.get("yaw", 0),
        }

    async def set_motors(self, left: int, right: int):
        """Set motor speeds (-255 to 255)."""
        await self.send({"cmd": "motor", "left": left, "right": right})

    async def set_servo(self, servo_id: int, angle: int):
        """Set servo angle (0-180 degrees)."""
        await self.send({"cmd": "servo", "id": servo_id, "angle": angle})

    async def set_led(self, r: int, g: int, b: int):
        """Set RGB LED color."""
        await self.send({"cmd": "led", "r": r, "g": g, "b": b})

    async def play_tone(self, freq: int, duration_ms: int):
        """Play a tone on the buzzer."""
        await self.send({"cmd": "tone", "freq": freq, "ms": duration_ms})

    async def disconnect(self):
        self.connected = False
        if self._reader_task:
            self._reader_task.cancel()
        if self._serial:
            try:
                self._serial.close()
            except Exception:
                pass
