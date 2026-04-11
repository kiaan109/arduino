"""
Critic Agent - Evaluates plan execution quality and response accuracy.
Provides quality scores and suggestions for improvement.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from nexus.agents.base_agent import BaseAgent
from nexus.agents.planner import Plan
from nexus.agents.executor import StepResult
from nexus.core.llm import LLMClient


CRITIQUE_PROMPT = """Evaluate this AI task execution:

Original goal: {goal}
Plan summary: {plan_summary}
Steps executed: {steps}
Final response: {response}

Rate on a scale of 0.0-1.0:
1. Goal achievement (was the goal accomplished?)
2. Response quality (accuracy, completeness, helpfulness)
3. Efficiency (did it use minimal steps?)
4. Clarity (was the response clear and well-structured?)

Return JSON:
{{
  "goal_achievement": 0.0-1.0,
  "response_quality": 0.0-1.0,
  "efficiency": 0.0-1.0,
  "clarity": 0.0-1.0,
  "overall": 0.0-1.0,
  "strengths": ["..."],
  "suggestions": ["..."]
}}"""


@dataclass
class CritiqueResult:
    goal_achievement: float = 0.0
    response_quality: float = 0.0
    efficiency: float = 0.0
    clarity: float = 0.0
    overall: float = 0.0
    strengths: List[str] = None
    suggestions: List[str] = None

    def __post_init__(self):
        if self.strengths is None:
            self.strengths = []
        if self.suggestions is None:
            self.suggestions = []


class CriticAgent(BaseAgent):
    """
    Self-evaluation agent. Scores execution quality and
    feeds improvement signals back to the learning system.
    """

    def __init__(self, llm: LLMClient):
        super().__init__(llm, name="critic")
        self._evaluations: List[CritiqueResult] = []

    async def evaluate(
        self,
        goal: str,
        plan: Plan,
        results: List[StepResult],
        response: str,
    ) -> CritiqueResult:
        """Evaluate a completed task execution."""
        steps_summary = "\n".join(
            f"  {r.step_id}. {r.step_desc}: {'OK' if r.success else 'FAILED'} - {r.output[:100]}"
            for r in results
        )

        raw = await self._json_call(
            prompt=CRITIQUE_PROMPT.format(
                goal=goal,
                plan_summary=plan.summary,
                steps=steps_summary,
                response=response[:400],
            ),
            temperature=0.2,
        )

        result = CritiqueResult(
            goal_achievement=raw.get("goal_achievement", 0.5),
            response_quality=raw.get("response_quality", 0.5),
            efficiency=raw.get("efficiency", 0.5),
            clarity=raw.get("clarity", 0.5),
            overall=raw.get("overall", 0.5),
            strengths=raw.get("strengths", []),
            suggestions=raw.get("suggestions", []),
        )
        self._evaluations.append(result)
        return result

    def average_quality(self) -> float:
        if not self._evaluations:
            return 0.0
        return sum(e.overall for e in self._evaluations) / len(self._evaluations)

    def recent_suggestions(self, n: int = 5) -> List[str]:
        suggestions = []
        for ev in reversed(self._evaluations[-n:]):
            suggestions.extend(ev.suggestions)
        return suggestions[:10]
