"""
Proactive Notifier — NEXUS pushes alerts and insights unprompted.

Like JARVIS saying "Sir, the reactor core temperature is elevated",
NEXUS notifies you about things it discovers while running autonomously.

Notifications appear inline in the terminal and can also be spoken.
"""

import asyncio
from typing import Optional, List, Dict
from datetime import datetime
from nexus.personality.persona import Persona


class Notification:
    def __init__(self, title: str, message: str, ntype: str, severity: str):
        self.title = title
        self.message = message
        self.type = ntype  # "insight", "alert", "greeting", "learning_update"
        self.severity = severity  # "low", "medium", "high", "critical"
        self.timestamp = datetime.now().isoformat()
        self.spoken = False
        self.displayed = False


class ProactiveNotifier:
    """
    Handles all proactive NEXUS communications.
    Works independently of the user chat — NEXUS speaks when it has something to say.
    """

    def __init__(self, persona: Persona, voice_engine=None):
        self.persona = persona
        self.voice = voice_engine
        self._notifications: List[Notification] = []
        self._unread: List[Notification] = []
        self._callbacks: List = []  # UI callbacks to push notifications

    def register_callback(self, fn):
        """Register a callback to receive notifications (e.g., CLI display)."""
        self._callbacks.append(fn)

    async def announce(self, message: str):
        """General announcement (startup, shutdown)."""
        notif = Notification(
            title=self.persona.name,
            message=message,
            ntype="announcement",
            severity="low",
        )
        await self._dispatch(notif)

    async def alert(self, title: str, message: str, severity: str = "medium"):
        """System or security alert."""
        prefix = self.persona.alert_prefix(severity)
        notif = Notification(
            title=f"{prefix} {title}",
            message=message,
            ntype="alert",
            severity=severity,
        )
        await self._dispatch(notif)

    async def share_insight(self, message: str):
        """Share a learning insight discovered autonomously."""
        intro = self.persona.insight_intro()
        notif = Notification(
            title=f"{self.persona.name} — Autonomous Insight",
            message=f"{intro} {message}",
            ntype="insight",
            severity="low",
        )
        await self._dispatch(notif)

    async def learning_update(self, summary: str):
        """Report on a completed learning cycle."""
        notif = Notification(
            title=f"{self.persona.name} — Learning Update",
            message=summary,
            ntype="learning_update",
            severity="low",
        )
        await self._dispatch(notif)

    async def _dispatch(self, notif: Notification):
        """Send notification to all registered outputs."""
        self._notifications.append(notif)
        self._unread.append(notif)

        # Push to registered callbacks (CLI display)
        for cb in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(cb):
                    asyncio.create_task(cb(notif))
                else:
                    cb(notif)
            except Exception:
                pass

        # Speak it if voice is available (for high-priority or announcements)
        if self.voice and notif.severity in ("high", "critical", "announcement"):
            await self.voice.speak(notif.message)

        notif.displayed = True

    def get_unread(self) -> List[Notification]:
        unread = list(self._unread)
        self._unread.clear()
        return unread

    def count(self) -> int:
        return len(self._notifications)
