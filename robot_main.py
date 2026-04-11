#!/usr/bin/env python3
"""
NEXUS Robot Mode — Runs NEXUS on a Raspberry Pi inside a physical robot.

Starts:
  - NEXUS AI engine with Ollama
  - Web server (accessible from phone/laptop)
  - Robot brain (camera, voice, motion, Arduino)
  - Autonomous learning daemon

Usage (on Raspberry Pi):
    python robot_main.py
    python robot_main.py --model phi3          # lighter model for Pi
    python robot_main.py --no-web              # no web server
    python robot_main.py --arduino /dev/ttyUSB0  # specify Arduino port
"""

import asyncio
import argparse
import sys
import os
import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def parse_args():
    p = argparse.ArgumentParser(description="NEXUS Robot Mode")
    p.add_argument("--model", "-m", default="phi3",
                   help="Ollama model (default: phi3, lighter for Raspberry Pi)")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--arduino", default=None, help="Arduino serial port")
    p.add_argument("--no-web", action="store_true", help="Disable web server")
    p.add_argument("--no-robot", action="store_true", help="Disable robot hardware")
    p.add_argument("--autonomous", action="store_true", help="Enable autonomous learning")
    p.add_argument("--voice", action="store_true", help="Enable TTS voice output")
    return p.parse_args()


async def main():
    args = parse_args()

    from nexus.core.engine import NexusEngine
    from nexus.personality.persona import Persona, PersonaConfig

    persona = Persona(PersonaConfig(name="NEXUS"))
    engine = NexusEngine(config={
        "model": args.model,
        "temperature": 0.7,
        "learning_interval": 5,
    })

    print("Starting NEXUS...", end="", flush=True)
    await engine.start()
    print(f" Ready (model: {engine.llm.active_model})")

    tasks = []

    # ── Robot brain ──
    if not args.no_robot:
        from nexus.robot.brain import RobotBrain
        robot = RobotBrain(engine=engine)
        if args.arduino:
            os.environ["ARDUINO_PORT"] = args.arduino
        try:
            await robot.start()
            print("Robot brain: online")
            tasks.append(asyncio.create_task(
                _keep_alive("robot")
            ))
        except Exception as e:
            print(f"Robot brain: failed ({e})")

    # ── Autonomous daemon ──
    if args.autonomous:
        from nexus.autonomous.daemon import AutonomousDaemon
        daemon = AutonomousDaemon(engine=engine, persona=persona)
        await daemon.start()
        print("Autonomous daemon: online")

    # ── Web server ──
    if not args.no_web:
        import uvicorn
        from web.server import app
        # Set the engine reference in the web server
        import web.server as ws_module
        ws_module.engine = engine
        ws_module.persona = persona

        config = uvicorn.Config(
            app, host="0.0.0.0", port=args.port, log_level="warning"
        )
        server = uvicorn.Server(config)
        print(f"Web server: http://0.0.0.0:{args.port}")
        tasks.append(asyncio.create_task(server.serve()))

    print(f"\nNEXUS Robot is live. Say 'Hey NEXUS' to talk to me.")
    print(f"Web interface: http://$(hostname -I | cut -d' ' -f1):{args.port}")
    print("Ctrl+C to stop.\n")

    # Handle shutdown
    loop = asyncio.get_event_loop()
    stop_event = asyncio.Event()

    def handle_signal(sig, frame):
        stop_event.set()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    await stop_event.wait()
    print("\nShutting down...")
    for t in tasks:
        t.cancel()
    await engine.stop()
    print("NEXUS offline.")


async def _keep_alive(name: str):
    """Dummy task to keep named subsystem in task list."""
    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted.")
