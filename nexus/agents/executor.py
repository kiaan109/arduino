"""
Executor Agent - Executes individual plan steps using available tools.
Handles tool selection, argument preparation, and result processing.
"""

from typing import Optional, Dict, Any
from dataclasses import dataclass

from nexus.agents.base_agent import BaseAgent
from nexus.agents.planner import PlanStep
from nexus.core.llm import LLMClient
from nexus.tools.registry import ToolRegistry


TOOL_ARG_PROMPT = """You are preparing arguments for a tool call.

Tool: {tool_name}
Tool description: {tool_desc}
Step goal: {step_description}
Available context: {context}

Generate the exact arguments for this tool call in JSON format.
Only include arguments that are needed and clearly specified.
Return ONLY a JSON object with the arguments."""


@dataclass
class StepResult:
    step_id: int
    step_desc: str
    tool_used: Optional[str]
    output: str
    success: bool
    error: Optional[str] = None


class ExecutorAgent(BaseAgent):
    """
    Executes plan steps by routing to appropriate tools.
    Handles argument inference, error recovery, and output formatting.
    """

    def __init__(self, llm: LLMClient, tools: ToolRegistry):
        super().__init__(llm, name="executor")
        self.tools = tools

    async def execute_step(
        self,
        step: PlanStep,
        context: Optional[str] = None,
    ) -> StepResult:
        """Execute a single plan step."""
        if not step.tool:
            # No tool — generate a text response for this step
            text = await self._text_call(
                prompt=f"Complete this task step: {step.description}"
                + (f"\n\nContext: {context}" if context else ""),
                temperature=0.6,
            )
            return StepResult(
                step_id=step.id,
                step_desc=step.description,
                tool_used=None,
                output=text,
                success=True,
            )

        # Resolve tool
        tool = self.tools.get(step.tool)
        if not tool:
            # Try to infer args and find alternative tool
            return StepResult(
                step_id=step.id,
                step_desc=step.description,
                tool_used=step.tool,
                output=f"Tool '{step.tool}' not found",
                success=False,
                error="tool_not_found",
            )

        # Get or infer tool arguments
        args = step.tool_args
        if not args:
            args = await self._infer_args(step, tool)

        # Execute tool
        try:
            result = await self.tools.execute(step.tool, **args)
            return StepResult(
                step_id=step.id,
                step_desc=step.description,
                tool_used=step.tool,
                output=str(result)[:1000],
                success=True,
            )
        except Exception as e:
            return StepResult(
                step_id=step.id,
                step_desc=step.description,
                tool_used=step.tool,
                output="",
                success=False,
                error=str(e),
            )

    async def _infer_args(self, step: PlanStep, tool: Any) -> Dict[str, Any]:
        """Use LLM to infer tool arguments from step description."""
        raw = await self._json_call(
            prompt=TOOL_ARG_PROMPT.format(
                tool_name=step.tool,
                tool_desc=getattr(tool, "description", ""),
                step_description=step.description,
                context=step.expected_output,
            ),
            temperature=0.2,
        )
        return raw if isinstance(raw, dict) else {}
