#!/usr/bin/env python3
"""
NEXUS - Self-Learning Autonomous AI
Entry point for the NEXUS system.

Usage:
    python main.py                  # Interactive CLI mode
    python main.py --model mistral  # Use specific model
    python main.py --chat "Hello"   # Single query mode
    python main.py --status         # Show system status
"""

import asyncio
import argparse
import sys
import os

# Ensure nexus package is importable from project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def parse_args():
    parser = argparse.ArgumentParser(
        description="NEXUS - Self-Learning Autonomous AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py
  python main.py --model llama3.1
  python main.py --chat "Explain quantum computing"
  python main.py --status
        """,
    )
    parser.add_argument(
        "--model", "-m",
        default="llama3.2",
        help="Ollama model to use (default: llama3.2)",
    )
    parser.add_argument(
        "--chat", "-c",
        default=None,
        help="Send a single message and exit",
    )
    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="Show system status and exit",
    )
    parser.add_argument(
        "--temperature", "-t",
        type=float,
        default=0.7,
        help="LLM temperature (0.0-1.0, default: 0.7)",
    )
    parser.add_argument(
        "--memory-path",
        default="./data/memories",
        help="Path for long-term memory storage",
    )
    parser.add_argument(
        "--no-learn",
        action="store_true",
        help="Disable self-learning (faster, no background processing)",
    )
    return parser.parse_args()


async def main():
    args = parse_args()

    # Check Ollama first
    if not await _check_ollama():
        print("\nError: Ollama is not running or not installed.")
        print("\nSetup steps:")
        print("  1. Install Ollama: https://ollama.ai")
        print("  2. Start Ollama: ollama serve")
        print(f"  3. Pull a model: ollama pull {args.model}")
        print("\nThen run NEXUS again.")
        sys.exit(1)

    # Build engine config
    config = {
        "model": args.model,
        "temperature": args.temperature,
        "memory_path": args.memory_path,
        "learning_interval": 0 if args.no_learn else 5,
    }

    # Import here to avoid slow startup when just checking args
    from nexus.core.engine import NexusEngine
    from nexus.interface.cli import NexusCLI

    engine = NexusEngine(config=config)

    print("Starting NEXUS...", end="", flush=True)
    await engine.start()
    print(" Ready!\n")

    if args.status:
        status = engine.status()
        print("NEXUS Status:")
        for k, v in status.items():
            print(f"  {k}: {v}")
        await engine.stop()
        return

    if args.chat:
        # Single-shot mode
        response = await engine.chat_once(args.chat)
        print(response)
        await engine.stop()
        return

    # Interactive CLI mode
    cli = NexusCLI(engine)
    await cli.run()


async def _check_ollama() -> bool:
    """Quick check if Ollama is running."""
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
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nNEXUS interrupted.")
        sys.exit(0)
