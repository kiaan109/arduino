"""
NEXUS CLI - Rich terminal interface for the self-learning AI.
Features streaming output, memory stats, tool status, and command history.
"""

import asyncio
import sys
import os
import time
from typing import Optional

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.live import Live
    from rich.spinner import Spinner
    from rich.columns import Columns
    from rich.table import Table
    from rich.markdown import Markdown
    from rich.prompt import Prompt
    from rich.rule import Rule
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from nexus.core.engine import NexusEngine


NEXUS_BANNER = """
 ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗
 ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝
 ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗
 ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║
 ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║
 ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝
"""

HELP_TEXT = """
[bold cyan]NEXUS Commands:[/bold cyan]
  /help          - Show this help
  /status        - Show system status and stats
  /memory        - Show memory stats
  /knowledge     - Show knowledge base stats
  /skills        - List learned skills
  /tools         - List available tools
  /goals         - Show autonomous goals
  /curiosity     - Show curiosity engine stats
  /system        - Show system resource stats
  /clear         - Clear conversation context
  /reflect       - Trigger a self-reflection cycle
  /learn         - Trigger manual learning from history
  /model <name>  - Switch LLM model
  /voice on|off  - Toggle TTS voice
  /exit, /quit   - Exit NEXUS

[bold yellow]Tips:[/bold yellow]
  - NEXUS learns from every conversation AND autonomously in background
  - Ask it to use tools: "search the web for...", "calculate..."
  - Complex tasks trigger autonomous planning automatically
  - Memories persist between sessions
  - Run python daemon.py for fully autonomous mode (no user needed)
"""

SLASH_COMMANDS = {
    "/help", "/status", "/memory", "/knowledge", "/skills",
    "/tools", "/goals", "/curiosity", "/system",
    "/clear", "/reflect", "/learn", "/voice", "/exit", "/quit",
}


class NexusCLI:
    """
    Rich terminal interface for NEXUS.
    Handles streaming output, command dispatch, UI rendering,
    and displays proactive autonomous notifications inline.
    """

    def __init__(
        self,
        engine: NexusEngine,
        daemon=None,
        persona=None,
        voice=None,
    ):
        self.engine = engine
        self.daemon = daemon
        self.persona = persona
        self.voice = voice
        self.console = Console(highlight=True) if HAS_RICH else None
        self._input_history: list = []

        # Register notification callback if daemon is running
        if daemon:
            daemon.notifier.register_callback(self._show_notification)

    def print(self, text: str, style: str = ""):
        if HAS_RICH and self.console:
            self.console.print(text, style=style if style else None)
        else:
            print(text)

    def _show_notification(self, notif):
        """Display autonomous notification inline."""
        color_map = {
            "low": "cyan", "medium": "yellow",
            "high": "red", "critical": "bold red"
        }
        color = color_map.get(notif.severity, "white")
        if HAS_RICH and self.console:
            self.console.print(
                f"\n[{color}][NEXUS][/{color}] {notif.message}",
                highlight=False,
            )
        else:
            print(f"\n[NEXUS] {notif.message}")

    def print_banner(self):
        if HAS_RICH and self.console:
            name = self.persona.name if self.persona else "NEXUS"
            autonomous_note = (
                "[green]Autonomous mode ON[/green]" if self.daemon
                else "[dim]Autonomous daemon: run python daemon.py[/dim]"
            )
            self.console.print(
                Panel(
                    Text(NEXUS_BANNER, style="bold cyan", justify="center"),
                    subtitle=f"[dim]Self-Learning Autonomous AI • {autonomous_note}[/dim]",
                    border_style="cyan",
                )
            )
            model = self.engine.llm.active_model or "loading..."
            voice_status = "On" if (self.voice and getattr(self.voice, 'is_available', False)) else "Off"
            self.console.print(
                f"[dim]Model: [cyan]{model}[/cyan]  |  "
                f"Session: [cyan]{self.engine.session_id}[/cyan]  |  "
                f"Voice: [cyan]{voice_status}[/cyan]  |  "
                f"Type [yellow]/help[/yellow] for commands[/dim]\n"
            )
        else:
            print(NEXUS_BANNER)
            print("NEXUS Self-Learning AI - type /help for commands\n")

    async def run(self):
        """Main interactive loop."""
        self.print_banner()

        while True:
            try:
                # Prompt
                if HAS_RICH and self.console:
                    user_input = await asyncio.get_event_loop().run_in_executor(
                        None,
                        lambda: Prompt.ask("\n[bold green]You[/bold green]"),
                    )
                else:
                    user_input = await asyncio.get_event_loop().run_in_executor(
                        None, lambda: input("\nYou: ")
                    )

                user_input = user_input.strip()
                if not user_input:
                    continue

                self._input_history.append(user_input)

                # Handle slash commands
                if user_input.startswith("/"):
                    handled = await self._handle_command(user_input)
                    if handled == "exit":
                        break
                    continue

                # AI response
                await self._stream_response(user_input)

            except (KeyboardInterrupt, EOFError):
                self.print("\n\n[dim]Interrupted. Type /exit to quit.[/dim]")
                break

        await self._shutdown()

    async def _stream_response(self, user_input: str):
        """Stream AI response with live rendering."""
        if HAS_RICH and self.console:
            self.console.print("\n[bold blue]NEXUS[/bold blue] ", end="")
        else:
            print("\nNEXUS: ", end="", flush=True)

        buffer = []
        start_time = time.monotonic()
        token_count = 0

        try:
            async for token in self.engine.chat(user_input):
                buffer.append(token)
                token_count += 1

                if HAS_RICH and self.console:
                    self.console.print(token, end="", markup=False)
                else:
                    print(token, end="", flush=True)

        except Exception as e:
            self.print(f"\n[red]Error: {e}[/red]")
            return

        elapsed = time.monotonic() - start_time

        if HAS_RICH and self.console:
            self.console.print(
                f"\n[dim]({elapsed:.1f}s)[/dim]"
            )
        else:
            print(f"\n({elapsed:.1f}s)")

    async def _handle_command(self, cmd: str) -> Optional[str]:
        """Handle slash commands. Returns 'exit' to quit."""
        parts = cmd.split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if command in ("/exit", "/quit"):
            self.print("[dim]Shutting down NEXUS...[/dim]")
            return "exit"

        elif command == "/help":
            if HAS_RICH and self.console:
                self.console.print(Panel(HELP_TEXT, title="Help", border_style="yellow"))
            else:
                print(HELP_TEXT)

        elif command == "/status":
            await self._show_status()

        elif command == "/memory":
            await self._show_memory()

        elif command == "/knowledge":
            self._show_knowledge()

        elif command == "/skills":
            self._show_skills()

        elif command == "/tools":
            self._show_tools()

        elif command == "/clear":
            self.engine.working_memory.clear()
            self.print("[green]Conversation context cleared.[/green]")

        elif command == "/reflect":
            self.print("[dim]Triggering self-reflection...[/dim]")
            episodes = await self.engine.episodic_memory.get_recent(10)
            result = await self.engine.reflector.reflect_on_session(
                episodes, self.engine.knowledge_base
            )
            if result:
                score = result.get("overall_score", 0)
                self.print(f"[cyan]Reflection complete. Session score: {score:.2f}[/cyan]")
                for s in result.get("improvements_for_next_time", [])[:3]:
                    self.print(f"  [yellow]>[/yellow] {s}")
            else:
                self.print("[dim]Not enough data for reflection yet.[/dim]")

        elif command == "/learn":
            self.print("[dim]Running learning cycle...[/dim]")
            episodes = await self.engine.episodic_memory.get_recent(20)
            result = await self.engine.self_learner.learn_from_episodes(episodes)
            self.print(
                f"[green]Learning complete:[/green] "
                f"{len(result.patterns)} patterns, "
                f"{result.facts_stored} facts stored"
            )

        elif command == "/model":
            if args:
                old = self.engine.llm.active_model
                self.engine.llm.active_model = args
                self.print(f"[cyan]Model switched: {old} → {args}[/cyan]")
            else:
                models = await self.engine.llm.list_models()
                self.print("[cyan]Available models:[/cyan]")
                for m in models:
                    marker = " [green](active)[/green]" if m == self.engine.llm.active_model else ""
                    self.print(f"  {m}{marker}")

        elif command == "/goals":
            self._show_goals()

        elif command == "/curiosity":
            self._show_curiosity()

        elif command == "/system":
            self._show_system()

        elif command == "/voice":
            await self._handle_voice(args)

        else:
            self.print(f"[yellow]Unknown command: {command}. Type /help for commands.[/yellow]")

        return None

    async def _show_status(self):
        status = self.engine.status()

        if HAS_RICH and self.console:
            table = Table(title="NEXUS Status", box=box.ROUNDED, border_style="cyan")
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="white")

            table.add_row("Session ID", status["session_id"])
            table.add_row("Active Model", status["model"] or "None")
            table.add_row("Conversation Turns", str(status["turns"]))
            table.add_row("Uptime", f"{status['uptime_seconds']}s")
            table.add_row("Working Memory", f"{status['working_memory_turns']} messages")
            table.add_row("Long-term Memories", str(self.engine.long_term_memory.count()))
            table.add_row("Episodes Stored", str(self.engine.episodic_memory.count()))
            table.add_row("Knowledge Entries", str(self.engine.knowledge_base.count()))
            table.add_row("Skills Learned", str(self.engine.skill_library.count()))
            table.add_row("Total LLM Calls", str(status["llm_stats"]["total_calls"]))
            table.add_row("Total Tokens", f"{status['llm_stats']['total_tokens']:,}")

            self.console.print(table)
        else:
            for k, v in status.items():
                print(f"  {k}: {v}")

    async def _show_memory(self):
        wm = self.engine.working_memory.summarize()
        lt_count = self.engine.long_term_memory.count()
        ep_count = self.engine.episodic_memory.count()

        self.print(f"[cyan]Memory Overview:[/cyan]")
        self.print(f"  Working memory: {wm}")
        self.print(f"  Long-term memories: {lt_count:,}")
        self.print(f"  Episodes: {ep_count:,}")

    def _show_knowledge(self):
        stats = self.engine.knowledge_base.stats()
        self.print(f"[cyan]Knowledge Base:[/cyan]")
        self.print(f"  Total entries: {stats['total_entries']:,}")
        self.print(f"  Categories:")
        for cat, count in stats.get("categories", {}).items():
            self.print(f"    {cat}: {count}")

    def _show_skills(self):
        skills = self.engine.skill_library.list_all()
        if not skills:
            self.print("[dim]No skills learned yet. Skills are acquired through use.[/dim]")
            return
        self.print(f"[cyan]Learned Skills ({len(skills)}):[/cyan]")
        for s in skills:
            rate = s.get("success_rate", 1.0)
            self.print(
                f"  [bold]{s['name']}[/bold] - {s['description'][:60]}"
                f" [dim](used {s['use_count']}x, {rate:.0%} success)[/dim]"
            )

    def _show_tools(self):
        tools = self.engine.tool_registry.list_tools()
        self.print(f"[cyan]Available Tools ({len(tools)}):[/cyan]")
        for t in tools:
            self.print(f"  [bold]{t['name']}[/bold] - {t['description']}")

    def _show_goals(self):
        if not self.daemon:
            self.print("[dim]Autonomous daemon not running. Start with: python daemon.py[/dim]")
            return
        goals = self.daemon.self_director.list_goals()
        if not goals:
            self.print("[dim]No active goals.[/dim]")
            return
        self.print(f"[cyan]Autonomous Goals ({len(goals)}):[/cyan]")
        for g in goals:
            status_color = {"pending": "yellow", "active": "green", "done": "dim"}.get(g["status"], "white")
            self.print(
                f"  [{status_color}][{g['status']}][/{status_color}] "
                f"[bold]{g['title']}[/bold] [dim](priority {g['priority']}, {g['attempts']} attempts)[/dim]"
            )

    def _show_curiosity(self):
        if not self.daemon:
            self.print("[dim]Autonomous daemon not running.[/dim]")
            return
        stats = self.daemon.curiosity.stats()
        self.print("[cyan]Curiosity Engine:[/cyan]")
        for k, v in stats.items():
            self.print(f"  {k}: {v}")

    def _show_system(self):
        if not self.daemon:
            # Show basic stats without daemon
            from nexus.monitor.system_watch import SystemWatcher
            watcher = SystemWatcher()
            stats = watcher.current_stats()
        else:
            stats = self.daemon.system_watcher.current_stats()

        self.print("[cyan]System Resources:[/cyan]")
        for k, v in stats.items():
            self.print(f"  {k}: {v}")

    async def _handle_voice(self, args: str):
        if not self.voice:
            self.print("[dim]Voice engine not initialized. Restart with --voice flag.[/dim]")
            return
        if args.lower() == "off":
            self.voice.enabled = False
            self.print("[yellow]Voice: Off[/yellow]")
        elif args.lower() == "on":
            self.voice.enabled = True
            self.print("[green]Voice: On[/green]")
            await self.voice.speak("Voice activated.")
        else:
            status = "On" if self.voice.enabled else "Off"
            self.print(f"[cyan]Voice status: {status}[/cyan]")
            self.print("Usage: /voice on | /voice off")

    async def _shutdown(self):
        self.print("\n[dim]Saving session data and running final learning pass...[/dim]")
        try:
            if self.daemon:
                await self.daemon.stop()
            await self.engine.stop()
        except Exception:
            pass
        if self.voice:
            self.voice.stop()
        self.print("[cyan]NEXUS session ended. All memories saved.[/cyan]")
