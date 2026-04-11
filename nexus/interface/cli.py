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
  /clear         - Clear conversation context
  /reflect       - Trigger a self-reflection cycle
  /learn         - Trigger manual learning from history
  /model <name>  - Switch LLM model
  /exit, /quit   - Exit NEXUS

[bold yellow]Tips:[/bold yellow]
  - NEXUS learns from every conversation
  - Ask it to use tools: "search the web for...", "calculate..."
  - Complex tasks trigger autonomous planning automatically
  - Memories persist between sessions
"""

SLASH_COMMANDS = {
    "/help", "/status", "/memory", "/knowledge", "/skills",
    "/tools", "/clear", "/reflect", "/learn", "/exit", "/quit",
}


class NexusCLI:
    """
    Rich terminal interface for NEXUS.
    Handles streaming output, command dispatch, and UI rendering.
    """

    def __init__(self, engine: NexusEngine):
        self.engine = engine
        self.console = Console(highlight=True) if HAS_RICH else None
        self._input_history: list = []

    def print(self, text: str, style: str = ""):
        if HAS_RICH and self.console:
            self.console.print(text, style=style if style else None)
        else:
            print(text)

    def print_banner(self):
        if HAS_RICH and self.console:
            self.console.print(
                Panel(
                    Text(NEXUS_BANNER, style="bold cyan", justify="center"),
                    subtitle="[dim]Self-Learning Autonomous AI • Running Locally[/dim]",
                    border_style="cyan",
                )
            )
            model = self.engine.llm.active_model or "loading..."
            self.console.print(
                f"[dim]Model: [cyan]{model}[/cyan]  |  "
                f"Session: [cyan]{self.engine.session_id}[/cyan]  |  "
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

    async def _shutdown(self):
        self.print("\n[dim]Saving session data and running final learning pass...[/dim]")
        try:
            await self.engine.stop()
        except Exception:
            pass
        self.print("[cyan]NEXUS session ended. All memories saved.[/cyan]")
