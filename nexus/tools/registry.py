"""
Tool Registry - Central hub for all NEXUS tools.
Handles registration, discovery, and safe execution of tools.
"""

import asyncio
import inspect
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass, field


@dataclass
class ToolSpec:
    name: str
    description: str
    fn: Callable
    parameters: Dict[str, str] = field(default_factory=dict)
    is_async: bool = False
    requires_confirmation: bool = False


class ToolRegistry:
    """
    Central registry for all tools available to NEXUS agents.
    Supports both sync and async tool functions.
    """

    def __init__(self):
        self._tools: Dict[str, ToolSpec] = {}

    def register(
        self,
        name: str,
        fn: Callable,
        description: str,
        parameters: Optional[Dict[str, str]] = None,
        requires_confirmation: bool = False,
    ):
        """Register a tool."""
        self._tools[name] = ToolSpec(
            name=name,
            description=description,
            fn=fn,
            parameters=parameters or {},
            is_async=asyncio.iscoroutinefunction(fn),
            requires_confirmation=requires_confirmation,
        )

    def register_defaults(self):
        """Register all built-in NEXUS tools."""
        from nexus.tools.calculator import calculator_tool
        from nexus.tools.code_exec import code_executor_tool
        from nexus.tools.file_ops import file_reader_tool, file_writer_tool
        from nexus.tools.web_search import web_search_tool
        from nexus.tools.system_info import system_info_tool

        self.register("calculator", calculator_tool, "Evaluate mathematical expressions")
        self.register(
            "code_executor",
            code_executor_tool,
            "Execute Python code safely in a sandbox",
            requires_confirmation=False,
        )
        self.register("file_reader", file_reader_tool, "Read contents of a local file")
        self.register(
            "file_writer",
            file_writer_tool,
            "Write content to a local file",
            requires_confirmation=True,
        )
        self.register("web_search", web_search_tool, "Search the web using DuckDuckGo")
        self.register("system_info", system_info_tool, "Get system information (CPU, memory, disk)")

    def get(self, name: str) -> Optional[ToolSpec]:
        return self._tools.get(name)

    def list_tools(self) -> List[Dict[str, str]]:
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]

    async def execute(self, name: str, **kwargs) -> Any:
        """Execute a tool by name with keyword arguments."""
        tool = self._tools.get(name)
        if not tool:
            raise ValueError(f"Unknown tool: {name}")

        if tool.is_async:
            return await tool.fn(**kwargs)
        else:
            # Run sync tools in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, lambda: tool.fn(**kwargs))

    def tools_description(self) -> str:
        """Return a formatted list of available tools."""
        lines = ["Available tools:"]
        for t in self._tools.values():
            lines.append(f"  - {t.name}: {t.description}")
        return "\n".join(lines)
