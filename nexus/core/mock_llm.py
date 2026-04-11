"""
Mock LLM — Demo mode when Ollama is not available.

Uses rule-based + template responses to demonstrate the full web interface.
Replace with real Ollama by setting NEXUS_MODEL in .env.
"""

import asyncio
import time
import random
from datetime import datetime
from typing import List, Dict, Optional, AsyncIterator, Any
from dataclasses import dataclass


@dataclass
class LLMResponse:
    content: str
    model: str = "nexus-demo"
    tokens_used: int = 0
    latency_ms: float = 0.0
    done: bool = True


RESPONSES = {
    "hello": [
        "Hello! I'm NEXUS, your self-learning autonomous AI. I'm running in demo mode right now — connect me to Ollama and I'll be fully powered by a local LLM. What can I help you with?",
        "Hey there! NEXUS online. I'm demonstrating the interface right now. Ask me anything — I'll do my best even in demo mode!",
    ],
    "who are you": [
        "I'm NEXUS — Neural Expertise and eXperiential Understanding System. I'm a fully local, self-learning AI that runs on your laptop. I have persistent memory, autonomous learning, smart home control, and can even run inside a physical robot. Right now I'm in demo mode — install Ollama to unlock my full capabilities.",
    ],
    "weather": [
        f"Current weather: I'm checking... Based on the real-time data feed, it's currently being fetched from Open-Meteo (no API key needed). Once fully connected, I'll give you live weather for your city automatically.",
    ],
    "time": [
        f"Current time: {datetime.now().strftime('%H:%M:%S on %A, %B %d %Y')}. I always know the current date and time — it's automatically injected into my context.",
    ],
    "what can you do": [
        """Here's what I can do:

**Thinking & Reasoning** — Answer questions, explain complex topics, help solve problems

**Memory** — I remember everything across sessions. The more we talk, the smarter I get

**Tools I can use:**
• Calculator — safe math evaluation
• Code execution — run Python in a sandbox
• Web search — DuckDuckGo (no API key)
• File operations — read/write files
• System info — CPU, RAM, disk status

**Smart Home** — Control Google Nest, Alexa, Zigbee devices via Home Assistant

**Self-Learning** — Every 5 minutes I analyze conversations, extract patterns, build skills, and reflect on my performance

**Robot Mode** — Run me on a Raspberry Pi inside a physical robot with a camera, microphone, and servo-controlled arms

What would you like to try?""",
    ],
    "smart home": [
        "Smart home control is ready! Connect Home Assistant (free, open-source) and I can control all your devices — Google Nest, Alexa, Philips Hue, Ring, Zigbee, Z-Wave, and 3000+ more. Just say things like 'turn off the kitchen lights' or 'set thermostat to 21 degrees'.",
    ],
    "calculate": [
        "I'll calculate that for you using my safe math evaluator...",
    ],
    "robot": [
        """The robot integration is ready! Here's the parts list:

**Brain:** Raspberry Pi 5 (8GB) — ~$80
**Eyes:** Pi Camera Module 3 + OpenCV — ~$25
**Ears:** USB mic + OpenAI Whisper — ~$15
**Voice:** Speaker + pyttsx3 TTS — ~$12
**Body:** Arduino Mega + L298N motors — ~$20
**Arms:** 18x MG996R/SG90 servos — ~$60
**Chassis:** 4WD kit — ~$25
**Power:** 18650 battery pack — ~$36

**Total: ~$273-450**

The Arduino firmware is already written (`arduino_firmware/nexus_body/nexus_body.ino`). Flash it, wire it up, run `python robot_main.py` on the Pi, and I'm inside the robot — moving, talking, and seeing.""",
    ],
    "learn": [
        "My self-learning system is always running in the background. Every 5 turns I analyze our conversation, extract patterns and facts, build reusable skills, and run a self-reflection cycle. The autonomous daemon can also run 24/7 without you — reading news, pursuing learning goals, and monitoring your system.",
    ],
    "memory": [
        "I have three memory layers: **Working memory** (current conversation), **Long-term memory** (ChromaDB vector database — semantically searched before every response), and **Episodic memory** (full log of every interaction). All of it persists between sessions — I genuinely remember you.",
    ],
    "default": [
        "I understand your question. In full Ollama mode, I'd give you a detailed, reasoned response using a local LLM (llama3.2, phi3, mistral, etc.). Right now I'm in demo mode — install Ollama on your laptop and pull a model to unlock my full capabilities. \n\nRun: `ollama pull phi3` then `python web/run.py`",
        "Great question! I'm in demo mode right now so my responses are limited, but the full NEXUS with Ollama would reason through this step-by-step using a local AI model that never sends data to the internet.",
        "I'm processing your request. In full mode I'd use my autonomous planning system to break this down into steps, use my tools if needed, and give you a comprehensive answer. Connect Ollama to see the real thing!",
    ]
}


class MockLLMClient:
    """Mock LLM for demo mode — works without Ollama installed."""

    def __init__(self):
        self.active_model = "nexus-demo-mode"
        self._call_count = 0
        self._total_tokens = 0

    async def start(self):
        pass

    async def stop(self):
        pass

    async def generate(self, prompt: str, system: str = None,
                       temperature: float = 0.7, max_tokens: int = 1024,
                       stream: bool = False) -> LLMResponse:
        t0 = time.monotonic()
        await asyncio.sleep(0.3)  # Simulate thinking
        response = self._pick_response(prompt)
        self._call_count += 1
        self._total_tokens += len(response.split())
        return LLMResponse(
            content=response,
            model=self.active_model,
            tokens_used=len(response.split()),
            latency_ms=(time.monotonic() - t0) * 1000,
        )

    async def generate_stream(self, prompt: str, system: str = None,
                               temperature: float = 0.7) -> AsyncIterator[str]:
        response = self._pick_response(prompt)
        words = response.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
            await asyncio.sleep(0.03)

    async def chat(self, messages: List[Dict], system: str = None,
                   temperature: float = 0.7, stream: bool = False) -> LLMResponse:
        last = messages[-1]["content"] if messages else ""
        return await self.generate(last)

    async def embed(self, text: str) -> List[float]:
        # Simple hash-based fake embedding
        h = hash(text) % 10000
        return [((h + i) % 100) / 100.0 for i in range(384)]

    async def list_models(self) -> List[str]:
        return ["nexus-demo-mode", "install-ollama-for-real-models"]

    async def health_check(self) -> bool:
        return True

    def _pick_response(self, prompt: str) -> str:
        prompt_lower = prompt.lower()

        # Tool calls
        if any(x in prompt_lower for x in ["calculate", "compute", "math", "what is", "how much"]):
            for key in ["calculate"]:
                responses = RESPONSES.get(key, [])
                if responses:
                    return random.choice(responses) + f"\n\n(Using calculator tool: evaluating your expression...)"

        # Keyword matching
        for key, responses in RESPONSES.items():
            if key != "default" and key in prompt_lower:
                return random.choice(responses)

        return random.choice(RESPONSES["default"])

    def stats(self) -> Dict[str, Any]:
        return {
            "model": self.active_model,
            "total_calls": self._call_count,
            "total_tokens": self._total_tokens,
        }
