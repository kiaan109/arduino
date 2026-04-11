#!/usr/bin/env python3
"""
NEXUS - Self-Learning Autonomous AI
Main entry point for interactive mode with integrated autonomous background learning.

Usage:
    python main.py                      # Interactive chat + background learning
    python main.py --voice              # Enable TTS voice (JARVIS-style)
    python main.py --autonomous         # Full autonomous mode (no chat, just learning)
    python main.py --model mistral      # Use specific model
    python main.py --chat "Hello"       # Single query mode
    python main.py --status             # Show system status

For headless always-on daemon:
    python daemon.py                    # Run 24/7 autonomous daemon
"""

import asyncio
import argparse
import sys
import os
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(
    level=logging.WARNING,  # Quiet by default in chat mode
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="NEXUS - Self-Learning Autonomous AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py
  python main.py --voice
  python main.py --model llama3.1
  python main.py --chat "Explain quantum computing"
  python main.py --status
  python daemon.py          # Full autonomous mode
        """,
    )
    parser.add_argument("--model", "-m", default="llama3.2", help="Ollama model")
    parser.add_argument("--chat", "-c", default=None, help="Single message mode")
    parser.add_argument("--status", "-s", action="store_true", help="Show status")
    parser.add_argument("--temperature", "-t", type=float, default=0.7)
    parser.add_argument("--voice", "-v", action="store_true", help="Enable TTS voice")
    parser.add_argument("--voice-rate", type=int, default=170, help="Speech rate")
    parser.add_argument("--autonomous", "-a", action="store_true",
                        help="Enable background autonomous learning in chat mode")
    parser.add_argument("--memory-path", default="./data/memories")
    parser.add_argument("--no-learn", action="store_true", help="Disable self-learning")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    return parser.parse_args()


async def main():
    args = parse_args()

    if args.debug:
        logging.getLogger("nexus").setLevel(logging.DEBUG)

    # Check Ollama
    if not await _check_ollama():
        print("\nError: Ollama is not running.")
        print("\nFix:")
        print("  1. Install: curl -fsSL https://ollama.ai/install.sh | sh")
        print("  2. Start:   ollama serve")
        print(f"  3. Model:   ollama pull {args.model}")
        sys.exit(1)

    from nexus.core.engine import NexusEngine
    from nexus.interface.cli import NexusCLI
    from nexus.personality.persona import Persona, PersonaConfig
    from nexus.personality.voice import VoiceEngine

    # Personality
    persona = Persona(PersonaConfig(name="NEXUS"))

    # Voice
    voice = None
    if args.voice:
        voice = VoiceEngine(enabled=True, rate=args.voice_rate)
        if not voice.is_available:
            print("Voice unavailable (install pyttsx3). Continuing without voice.")

    # Engine
    config = {
        "model": args.model,
        "temperature": args.temperature,
        "memory_path": args.memory_path,
        "learning_interval": 0 if args.no_learn else 5,
    }

    engine = NexusEngine(config=config)
    print(f"Starting {persona.name}...", end="", flush=True)
    await engine.start()
    print(" Ready.")

    # Status mode
    if args.status:
        status = engine.status()
        print(f"\n{persona.name} Status:")
        for k, v in status.items():
            print(f"  {k}: {v}")
        await engine.stop()
        return

    # Single chat mode
    if args.chat:
        response = await engine.chat_once(args.chat)
        print(response)
        await engine.stop()
        return

    # Autonomous daemon (background) + chat
    daemon = None
    if args.autonomous:
        from nexus.autonomous.daemon import AutonomousDaemon
        daemon = AutonomousDaemon(engine=engine, persona=persona)
        if voice:
            daemon.notifier.voice = voice
        await daemon.start()
        print("[Autonomous learning: active in background]")

    # Interactive CLI
    cli = NexusCLI(
        engine=engine,
        daemon=daemon,
        persona=persona,
        voice=voice,
    )
    await cli.run()


async def _check_ollama() -> bool:
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get(
                "http://localhost:11434/api/tags",
                timeout=aiohttp.ClientTimeout(total=3),
            ) as r:
                return r.status == 200
    except Exception:
        return False


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nNEXUS interrupted.")
        sys.exit(0)
