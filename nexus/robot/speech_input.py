"""
Speech Input — Microphone-based voice command listener for the robot.

Wake word detection: "Hey NEXUS" (or just "NEXUS")
Speech-to-text: OpenAI Whisper (tiny model, runs on CPU)

Can also use Google Speech API (requires internet) or
Vosk (fully offline, smaller but less accurate).
"""

import asyncio
import threading
import queue
from typing import Callable, Optional


class SpeechListener:
    """
    Always-on microphone listener with wake word detection.
    Runs in a background thread to avoid blocking the main loop.
    """

    def __init__(
        self,
        wake_word: str = "nexus",
        on_command: Optional[Callable] = None,
        model_size: str = "tiny",  # tiny, base, small
    ):
        self.wake_word = wake_word.lower()
        self.on_command = on_command
        self.model_size = model_size
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._command_queue: queue.Queue = queue.Queue()
        self._whisper = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def start(self):
        """Start listening in a background thread."""
        self._loop = asyncio.get_event_loop()
        self._running = True
        self._thread = threading.Thread(
            target=self._listen_loop,
            daemon=True,
            name="nexus-ears",
        )
        self._thread.start()

    def _listen_loop(self):
        """Background thread: continuous microphone listening."""
        try:
            import speech_recognition as sr  # SpeechRecognition package
            import whisper

            recognizer = sr.Recognizer()
            recognizer.dynamic_energy_threshold = True
            recognizer.pause_threshold = 0.8

            # Load Whisper model (downloads on first run)
            self._whisper = whisper.load_model(self.model_size)

            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=1)
                print(f"[Voice] Listening for wake word: '{self.wake_word}'")

                while self._running:
                    try:
                        audio = recognizer.listen(source, timeout=2, phrase_time_limit=8)
                        # Fast recognition for wake word detection
                        try:
                            quick_text = recognizer.recognize_google(audio).lower()
                        except Exception:
                            quick_text = ""

                        if self.wake_word in quick_text or not quick_text:
                            # Full Whisper transcription
                            audio_data = audio.get_wav_data()
                            result = self._whisper.transcribe(
                                audio_data, language="en", fp16=False
                            )
                            text = result.get("text", "").strip()
                            if text and self.wake_word in text.lower():
                                # Remove wake word from command
                                cmd = text.lower().replace(self.wake_word, "").strip()
                                if cmd and self.on_command:
                                    asyncio.run_coroutine_threadsafe(
                                        self.on_command(cmd), self._loop
                                    )
                    except Exception:
                        pass

        except ImportError as e:
            print(f"[Voice Input] Missing package: {e}")
            print("Install: pip install SpeechRecognition openai-whisper pyaudio")
        except Exception as e:
            print(f"[Voice Input] Error: {e}")

    def stop(self):
        self._running = False
