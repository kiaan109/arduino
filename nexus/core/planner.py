"""
Goal Planner - Decomposes high-level goals into executable step sequences.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PlanStep:
    description: str
    tool: Optional[str] = None
    tool_args: dict = field(default_factory=dict)
    depends_on: List[int] = field(default_factory=list)
    expected_output: str = ""


@dataclass
class Plan:
    goal: str
    summary: str
    steps: List[PlanStep] = field(default_factory=list)
    estimated_complexity: str = "medium"

    def add_step(self, description: str, tool: Optional[str] = None, **kwargs) -> "Plan":
        self.steps.append(PlanStep(description=description, tool=tool, tool_args=kwargs))
        return self
