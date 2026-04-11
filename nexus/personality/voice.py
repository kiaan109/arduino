"""
Voice Engine — Text-to-Speech for NEXUS.

NEXUS can speak out loud like JARVIS.
Supports pyttsx3 (offline, always available) and
optionally espeak/festival on Linux.

Falls back gracefully if no TTS is available.
"""

import asyncio
import threading
import queue
from typing import Optional


class VoiceEngine:
    """
    Async-compatible TTS engine.
    Speaks in a background thread so it never blocks the main loop.
    """

    def __init__(self, enabled: bool = True, rate: int = 175, volume: float = 0.9):
        self.enabled = enabled
        self.rate = rate
        self.volume = volume
        self._engine = None
        self._speech_queue: queue.Queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._available = False

        if enabled:
            self._init_engine()

    def _init_engine(self):
        """Try to initialize TTS engine."""
        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", self.rate)
            self._engine.setProperty("volume", self.volume)

            # Try to find a good voice
            voices = self._engine.getProperty("voices")
            if voices:
                # Prefer a male English voice for the JARVIS feel
                for v in voices:
                    vid = str(getattr(v, "id", "")).lower()
                    if "en" in vid and ("male" in vid or "david" in vid or "alex" in vid):
                        self._engine.setProperty("voice", v.id)
                        break

            self._available = True
            self._start_speech_thread()
        except ImportError:
            self._available = False
        except Exception:
            self._available = False

    def _start_speech_thread(self):
        """Start background TTS thread."""
        self._thread = threading.Thread(
            target=self._speech_worker,
            daemon=True,
            name="nexus-voice",
        )
        self._thread.start()

    def _speech_worker(self):
        """Worker thread that processes the speech queue."""
        while True:
            try:
                text = self._speech_queue.get(timeout=1)
                if text is None:
                    break
                if self._engine and self._available:
                    try:
                        self._engine.say(text)
                        self._engine.runAndWait()
                    except Exception:
                        pass
                self._speech_queue.task_done()
            except queue.Empty:
                continue
            except Exception:
                break

    async def speak(self, text: str):
        """Speak text asynchronously (non-blocking)."""
        if not self.enabled or not self._available:
            return
        # Clean text for speech
        clean = self._clean_for_speech(text)
        if clean:
            self._speech_queue.put(clean)

    async def speak_sync(self, text: str):
        """Speak and wait for completion."""
        if not self.enabled or not self._available:
            return
        clean = self._clean_for_speech(text)
        if clean:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self._speak_direct(clean)
            )

    def _speak_direct(self, text: str):
        """Directly speak (blocking, for sync use)."""
        try:
            if self._engine:
                self._engine.say(text)
                self._engine.runAndWait()
        except Exception:
            pass

    def _clean_for_speech(self, text: str) -> str:
        """Remove markdown and special chars for clean speech."""
        import re
        text = re.sub(r'\*+', '', text)
        text = re.sub(r'`+[^`]*`+', '', text)
        text = re.sub(r'#+\s*', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = re.sub(r'https?://\S+', 'a link', text)
        text = re.sub(r'\s+', ' ', text)
        # Limit speech length
        return text.strip()[:300]

    def set_rate(self, rate: int):
        self.rate = rate
        if self._engine:
            try:
                self._engine.setProperty("rate", rate)
            except Exception:
                pass

    def stop(self):
        """Stop TTS engine."""
        if self._speech_queue:
            self._speech_queue.put(None)
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass

    @property
    def is_available(self) -> bool:
        return self._available
