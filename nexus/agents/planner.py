"""
Planner Agent - Decomposes complex goals into executable step plans.
Uses Chain-of-Thought reasoning to generate structured action plans.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from nexus.agents.base_agent import BaseAgent
from nexus.core.llm import LLMClient


PLANNING_SYSTEM = """You are a strategic planning agent. Your job is to decompose complex goals into clear, executable steps.

Rules:
- Each step should be atomic and achievable
- Specify which tool to use for each step if applicable
- Consider dependencies between steps
- Be realistic about what's possible with available tools

Available tools: calculator, code_executor, web_search, file_reader, file_writer,
                 system_info, shell_command, knowledge_search"""


PLANNING_PROMPT = """Break down this goal into a step-by-step execution plan:

Goal: {goal}

Context from memory:
{memory_context}

Create a JSON plan:
{{
  "summary": "one-line summary of the plan",
  "complexity": "simple|medium|complex",
  "steps": [
    {{
      "id": 1,
      "description": "what to do",
      "tool": "tool_name or null",
      "tool_args": {{}},
      "depends_on": [],
      "expected_output": "what this step produces"
    }}
  ]
}}

Keep steps minimal — only what's truly needed. Max 6 steps."""


@dataclass
class PlanStep:
    id: int
    description: str
    tool: Optional[str] = None
    tool_args: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[int] = field(default_factory=list)
    expected_output: str = ""


@dataclass
class Plan:
    goal: str
    summary: str
    complexity: str
    steps: List[PlanStep] = field(default_factory=list)

    @classmethod
    def simple(cls, goal: str) -> "Plan":
        """Create a trivial single-step plan."""
        return cls(
            goal=goal,
            summary=f"Respond directly to: {goal[:60]}",
            complexity="simple",
            steps=[PlanStep(id=1, description="Generate direct response", tool=None)],
        )


class PlannerAgent(BaseAgent):
    """
    Creates structured execution plans for complex tasks.
    Falls back to simple plans when LLM planning fails.
    """

    def __init__(self, llm: LLMClient):
        super().__init__(llm, name="planner")

    async def create_plan(
        self,
        goal: str,
        memories: Optional[List[Dict]] = None,
    ) -> Plan:
        """Generate an execution plan for the given goal."""
        memory_context = self._format_memories(memories or [])

        raw = await self._json_call(
            prompt=PLANNING_PROMPT.format(goal=goal, memory_context=memory_context),
            system=PLANNING_SYSTEM,
            temperature=0.3,
        )

        if not raw or "steps" not in raw:
            return Plan.simple(goal)

        steps = []
        for s in raw.get("steps", []):
            steps.append(PlanStep(
                id=s.get("id", len(steps) + 1),
                description=s.get("description", ""),
                tool=s.get("tool"),
                tool_args=s.get("tool_args", {}),
                depends_on=s.get("depends_on", []),
                expected_output=s.get("expected_output", ""),
            ))

        return Plan(
            goal=goal,
            summary=raw.get("summary", goal[:80]),
            complexity=raw.get("complexity", "medium"),
            steps=steps,
        )

    def _format_memories(self, memories: List[Dict]) -> str:
        if not memories:
            return "No relevant prior context."
        lines = [f"- {m.get('content', '')[:100]}" for m in memories[:3]]
        return "\n".join(lines)
