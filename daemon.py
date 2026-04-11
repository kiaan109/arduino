#!/usr/bin/env python3
"""
NEXUS Daemon — Run NEXUS as a fully autonomous background process.

This runs NEXUS 24/7 WITHOUT any user interaction needed.
It learns on its own, monitors your system, reads news, sets goals,
and can notify you when it discovers something interesting.

Usage:
    python daemon.py                # Start autonomous daemon
    python daemon.py --voice        # Enable TTS voice
    python daemon.py --model phi3   # Use lighter model for background
    python daemon.py --status       # Show daemon status
    python daemon.py --stop         # Stop running daemon
"""

import asyncio
import argparse
import signal
import sys
import os
import json
import logging
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("data/nexus_daemon.log", mode="a"),
    ],
)
logger = logging.getLogger("nexus")

PID_FILE = Path("data/.daemon.pid")
STATUS_FILE = Path("data/.daemon_status.json")


def parse_args():
    parser = argparse.ArgumentParser(description="NEXUS Autonomous Daemon")
    parser.add_argument("--model", "-m", default="llama3.2", help="Ollama model")
    parser.add_argument("--voice", "-v", action="store_true", help="Enable TTS voice")
    parser.add_argument("--voice-rate", type=int, default=170, help="TTS speech rate")
    parser.add_argument("--status", action="store_true", help="Show daemon status")
    parser.add_argument("--stop", action="store_true", help="Stop running daemon")
    parser.add_argument("--quiet", action="store_true", help="Suppress terminal output")
    parser.add_argument(
        "--learning-interval", type=int, default=2,
        help="Learning cycle interval (minutes)"
    )
    return parser.parse_args()


async def run_daemon(args):
    """Main daemon entry point."""
    from nexus.core.engine import NexusEngine
    from nexus.autonomous.daemon import AutonomousDaemon
    from nexus.personality.persona import Persona, PersonaConfig
    from nexus.personality.voice import VoiceEngine

    os.makedirs("data", exist_ok=True)

    # Check Ollama
    if not await _check_ollama():
        print("ERROR: Ollama not running. Start it with: ollama serve")
        sys.exit(1)

    # Initialize personality
    persona = Persona(PersonaConfig(
        name="NEXUS",
        curiosity=0.95,
        proactivity=0.9,
    ))

    # Initialize voice
    voice = None
    if args.voice:
        voice = VoiceEngine(enabled=True, rate=args.voice_rate)
        if not voice.is_available:
            print("Voice: pyttsx3 not available. Run: pip install pyttsx3")
            print("Continuing without voice.")
        else:
            print("Voice: Online")

    # Initialize engine
    engine = NexusEngine(config={
        "model": args.model,
        "temperature": 0.7,
        "learning_interval": args.learning_interval,
    })

    print(f"Starting {persona.name}...", end="", flush=True)
    await engine.start()
    print(" Ready.")

    # Override system prompt with persona
    from nexus.core import engine as engine_module
    engine_module.NEXUS_SYSTEM_PROMPT = persona.system_prompt_fragment()

    # Initialize daemon
    daemon = AutonomousDaemon(engine=engine, persona=persona)

    # Set up voice in notifier
    if voice:
        daemon.notifier.voice = voice

    # Terminal notification printer
    def print_notification(notif):
        ts = datetime.now().strftime("%H:%M:%S")
        level_colors = {
            "low": "\033[36m",      # Cyan
            "medium": "\033[33m",   # Yellow
            "high": "\033[31m",     # Red
            "critical": "\033[35m", # Magenta
        }
        reset = "\033[0m"
        color = level_colors.get(notif.severity, "")
        print(f"\n{color}[{ts}] {notif.title}{reset}")
        print(f"  {notif.message}")

    daemon.notifier.register_callback(print_notification)

    # Handle shutdown signals
    loop = asyncio.get_event_loop()
    shutdown_event = asyncio.Event()

    def signal_handler(sig, frame):
        print("\n\nShutdown signal received...")
        shutdown_event.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Write PID file
    PID_FILE.parent.mkdir(exist_ok=True)
    PID_FILE.write_text(str(os.getpid()))

    print(f"\n{'=' * 50}")
    print(f"  {persona.name} AUTONOMOUS DAEMON")
    print(f"{'=' * 50}")
    print(f"  Model     : {engine.llm.active_model}")
    print(f"  Voice     : {'On' if (voice and voice.is_available) else 'Off'}")
    print(f"  PID       : {os.getpid()}")
    print(f"  Log       : data/nexus_daemon.log")
    print(f"{'=' * 50}")
    print(f"\n{persona.name} is now learning autonomously.")
    print("Proactive insights will appear here as discovered.")
    print("Press Ctrl+C to stop.\n")

    # Start daemon
    await daemon.start()

    # Status update loop
    async def status_printer():
        while not shutdown_event.is_set():
            await asyncio.sleep(60)
            if not shutdown_event.is_set():
                s = daemon.status()
                kb = engine.knowledge_base.count()
                ep = engine.episodic_memory.count()
                print(
                    f"\n[Status] Cycles: {s['cycles']} | "
                    f"Knowledge: {kb} entries | "
                    f"Episodes: {ep} | "
                    f"Queue: {s['curiosity_queue']} questions | "
                    f"Goals: {s['active_goals']}"
                )
                # Save status to file
                STATUS_FILE.write_text(json.dumps({
                    **s,
                    "knowledge_entries": kb,
                    "episodes": ep,
                    "model": engine.llm.active_model,
                    "updated_at": datetime.now().isoformat(),
                }, indent=2))

    asyncio.create_task(status_printer())

    # Wait for shutdown
    await shutdown_event.wait()

    print("\nShutting down...")
    await daemon.stop()
    await engine.stop()

    if voice:
        voice.stop()

    PID_FILE.unlink(missing_ok=True)
    print(f"{persona.name} offline. All knowledge preserved.")


def show_status():
    """Show status of running daemon."""
    if STATUS_FILE.exists():
        try:
            data = json.loads(STATUS_FILE.read_text())
            print("\nNEXUS Daemon Status:")
            for k, v in data.items():
                print(f"  {k}: {v}")
        except Exception:
            print("Status file unreadable.")
    else:
        print("No daemon status found. Is NEXUS running?")

    if PID_FILE.exists():
        pid = PID_FILE.read_text().strip()
        print(f"  PID: {pid}")
        # Check if actually running
        try:
            os.kill(int(pid), 0)
            print(f"  Process: Running")
        except ProcessLookupError:
            print(f"  Process: Not running (stale PID file)")


def stop_daemon():
    """Stop a running daemon."""
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            os.kill(pid, signal.SIGTERM)
            print(f"Sent stop signal to NEXUS daemon (PID {pid})")
        except (ProcessLookupError, ValueError):
            print("No running daemon found.")
            PID_FILE.unlink(missing_ok=True)
    else:
        print("No running daemon PID file found.")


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
    args = parse_args()

    if args.status:
        show_status()
        sys.exit(0)

    if args.stop:
        stop_daemon()
        sys.exit(0)

    try:
        asyncio.run(run_daemon(args))
    except KeyboardInterrupt:
        print("\nDaemon interrupted.")
