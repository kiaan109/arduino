"""
Reflector - Self-reflection and meta-cognitive improvement.

NEXUS reflects on its own performance, identifies what went well/poorly,
and generates actionable self-improvement notes.
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime

from nexus.core.llm import LLMClient
from nexus.knowledge.knowledge_base import KnowledgeBase


REFLECTION_PROMPT = """You are an AI system reflecting on your recent interactions.
Analyze the following conversation episodes and provide honest, actionable self-reflection.

Episodes:
{episodes}

Reflect on:
1. Quality of responses (were they accurate, helpful, complete?)
2. Any reasoning errors or logical mistakes
3. Cases where you were uncertain but should have said so
4. Areas where you showed improvement
5. Patterns in user needs you could better anticipate

Provide a structured reflection in JSON:
{{
  "strengths": ["what went well"],
  "weaknesses": ["what could be improved"],
  "errors": ["specific mistakes made"],
  "improvements_for_next_time": ["concrete changes to make"],
  "confidence_calibration": "honest assessment of uncertainty handling",
  "overall_score": 0.0-1.0
}}"""


SESSION_SUMMARY_PROMPT = """Summarize this AI session into a concise knowledge entry.

Session episodes:
{episodes}

Create a summary that captures:
- Main topics discussed
- Key knowledge shared or learned
- User goals/needs identified
- Successful strategies used

Keep it under 200 words, factual and useful for future reference."""


class Reflector:
    """
    Self-reflection engine. Generates introspective analysis of performance
    and maintains a running log of self-improvement insights.
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm
        self._reflections: List[Dict] = []
        self._session_scores: List[float] = []

    async def reflect_on_session(
        self,
        episodes: List[Dict],
        knowledge_base: KnowledgeBase,
    ) -> Dict[str, Any]:
        """Generate reflection and store insights."""
        if len(episodes) < 2:
            return {}

        ep_text = self._format_episodes(episodes)
        reflection = await self._get_reflection(ep_text)

        if reflection:
            # Store self-awareness insights in knowledge base
            for strength in reflection.get("strengths", []):
                knowledge_base.store(
                    f"Reflection - Strength: {strength}",
                    category="self_reflection",
                    source="reflector",
                )
            for improvement in reflection.get("improvements_for_next_time", []):
                knowledge_base.store(
                    f"Self-improvement note: {improvement}",
                    category="self_improvement",
                    source="reflector",
                )
            for error in reflection.get("errors", []):
                knowledge_base.store(
                    f"Error to avoid: {error}",
                    category="error_pattern",
                    source="reflector",
                )

            score = reflection.get("overall_score", 0.5)
            self._session_scores.append(score)
            self._reflections.append({
                "timestamp": datetime.now().isoformat(),
                "reflection": reflection,
                "episode_count": len(episodes),
            })

        return reflection

    async def generate_session_summary(
        self,
        episodes: List[Dict],
        knowledge_base: KnowledgeBase,
    ) -> str:
        """Generate and store a session summary."""
        if not episodes:
            return ""

        ep_text = self._format_episodes(episodes)
        response = await self.llm.generate(
            prompt=SESSION_SUMMARY_PROMPT.format(episodes=ep_text),
            temperature=0.4,
            max_tokens=300,
        )
        summary = response.content.strip()

        if summary:
            knowledge_base.store(
                f"Session summary ({datetime.now().date()}): {summary}",
                category="session_summary",
                source="reflector",
            )

        return summary

    async def _get_reflection(self, ep_text: str) -> Dict:
        try:
            response = await self.llm.generate(
                prompt=REFLECTION_PROMPT.format(episodes=ep_text),
                temperature=0.4,
                max_tokens=800,
            )
            text = response.content.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            return json.loads(text)
        except Exception:
            return {}

    def _format_episodes(self, episodes: List[Dict], max_ep: int = 8) -> str:
        lines = []
        for i, ep in enumerate(episodes[-max_ep:], 1):
            u = ep.get("user_input", "")[:120]
            r = ep.get("response", "")[:180]
            lines.append(f"[{i}] User: {u}\n     AI: {r}")
        return "\n\n".join(lines)

    def average_score(self) -> float:
        if not self._session_scores:
            return 0.0
        return sum(self._session_scores) / len(self._session_scores)

    def get_reflections(self) -> List[Dict]:
        return list(self._reflections)
