"""
Motion Controller — High-level robot movement commands.
Translates human-readable commands into motor/servo signals.
"""

import asyncio
from typing import Optional


class MotionController:
    """
    Controls robot movement and arm/head servos.

    Motor layout (differential drive):
      Left motor  → Arduino pins 5, 6 (PWM)
      Right motor → Arduino pins 9, 10 (PWM)

    Servo layout (18 servos):
      0: Head pan (left/right)
      1: Head tilt (up/down)
      2-8: Right arm (shoulder, elbow, wrist, 4 fingers)
      9-15: Left arm
      16-17: Torso twist
    """

    # Servo IDs
    HEAD_PAN = 0
    HEAD_TILT = 1
    RIGHT_SHOULDER = 2
    RIGHT_ELBOW = 3
    RIGHT_WRIST = 4
    LEFT_SHOULDER = 9
    LEFT_ELBOW = 10
    LEFT_WRIST = 11

    def __init__(self, arduino=None):
        self.arduino = arduino
        self._speed = 180  # Default motor speed (0-255)
        self._is_moving = False

    async def forward(self, speed: int = 180, duration: float = 0.0):
        if self.arduino:
            await self.arduino.set_motors(speed, speed)
            self._is_moving = True
        if duration > 0:
            await asyncio.sleep(duration)
            await self.stop()

    async def backward(self, speed: int = 180, duration: float = 0.0):
        if self.arduino:
            await self.arduino.set_motors(-speed, -speed)
            self._is_moving = True
        if duration > 0:
            await asyncio.sleep(duration)
            await self.stop()

    async def turn_left(self, speed: int = 150, duration: float = 0.5):
        if self.arduino:
            await self.arduino.set_motors(-speed, speed)
        await asyncio.sleep(duration)
        await self.stop()

    async def turn_right(self, speed: int = 150, duration: float = 0.5):
        if self.arduino:
            await self.arduino.set_motors(speed, -speed)
        await asyncio.sleep(duration)
        await self.stop()

    async def stop(self):
        if self.arduino:
            await self.arduino.set_motors(0, 0)
        self._is_moving = False

    async def avoid_obstacle(self):
        """Simple obstacle avoidance: back up and turn."""
        await self.backward(speed=150, duration=0.5)
        await self.turn_right(duration=0.6)

    async def look_at(self, pan: int = 90, tilt: int = 90):
        """Move head to look in a direction (0-180 degrees)."""
        if self.arduino:
            await self.arduino.set_servo(self.HEAD_PAN, pan)
            await self.arduino.set_servo(self.HEAD_TILT, tilt)

    async def nod(self):
        """Nod head yes."""
        for angle in [70, 110, 70, 110, 90]:
            if self.arduino:
                await self.arduino.set_servo(self.HEAD_TILT, angle)
            await asyncio.sleep(0.2)

    async def shake_head(self):
        """Shake head no."""
        for angle in [60, 120, 60, 120, 90]:
            if self.arduino:
                await self.arduino.set_servo(self.HEAD_PAN, angle)
            await asyncio.sleep(0.2)

    async def wave(self):
        """Wave with right arm."""
        if not self.arduino:
            return
        # Raise arm
        await self.arduino.set_servo(self.RIGHT_SHOULDER, 45)
        await asyncio.sleep(0.3)
        # Wave wrist
        for _ in range(3):
            await self.arduino.set_servo(self.RIGHT_WRIST, 60)
            await asyncio.sleep(0.2)
            await self.arduino.set_servo(self.RIGHT_WRIST, 120)
            await asyncio.sleep(0.2)
        # Lower arm
        await self.arduino.set_servo(self.RIGHT_SHOULDER, 90)
        await self.arduino.set_servo(self.RIGHT_WRIST, 90)

    async def point_at(self, direction: str = "forward"):
        """Point arm in a direction."""
        if not self.arduino:
            return
        angles = {
            "forward": (45, 170, 90),
            "left": (90, 170, 90),
            "right": (0, 170, 90),
            "up": (10, 90, 90),
        }
        shoulder, elbow, wrist = angles.get(direction, (90, 90, 90))
        await self.arduino.set_servo(self.RIGHT_SHOULDER, shoulder)
        await self.arduino.set_servo(self.RIGHT_ELBOW, elbow)
        await self.arduino.set_servo(self.RIGHT_WRIST, wrist)

    async def home_position(self):
        """Move all servos to neutral/home position."""
        if not self.arduino:
            return
        for servo_id in range(18):
            await self.arduino.set_servo(servo_id, 90)
            await asyncio.sleep(0.02)
