"""
Self-Learner - The core self-improvement engine.

Analyzes past episodes, extracts patterns, consolidates knowledge,
and builds reusable skills. Runs as a background task.
"""

import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

from nexus.core.llm import LLMClient
from nexus.memory.episodic import EpisodicMemory
from nexus.knowledge.knowledge_base import KnowledgeBase
from nexus.knowledge.skill_library import SkillLibrary


PATTERN_EXTRACTION_PROMPT = """Analyze these recent interaction episodes and extract:
1. Recurring question patterns or topics
2. Effective response strategies used
3. Any mistakes or suboptimal responses
4. Knowledge gaps that appeared
5. User preferences or communication style

Episodes:
{episodes}

Respond in JSON format:
{{
  "patterns": ["pattern1", "pattern2"],
  "effective_strategies": ["strategy1", "strategy2"],
  "knowledge_gaps": ["gap1", "gap2"],
  "improvements": ["improvement1", "improvement2"]
}}"""


SKILL_EXTRACTION_PROMPT = """Review these interaction episodes and identify reusable skills or procedures that were demonstrated.

A "skill" is a repeatable, generalizable procedure for solving a type of problem.

Episodes:
{episodes}

Identify up to 3 skills. For each skill, provide:
- name: short skill name
- description: what it does
- trigger: when to use it
- steps: list of steps to execute

Respond in JSON format:
{{
  "skills": [
    {{
      "name": "...",
      "description": "...",
      "trigger": "...",
      "steps": ["step1", "step2"]
    }}
  ]
}}"""


KNOWLEDGE_EXTRACTION_PROMPT = """Extract factual knowledge and insights from these episodes that should be remembered long-term.

Focus on:
- Facts learned during the conversation
- Successful problem-solving approaches
- User-specific preferences or context
- Domain knowledge demonstrated

Episodes:
{episodes}

Respond in JSON:
{{
  "facts": ["fact1", "fact2"],
  "insights": ["insight1", "insight2"],
  "user_preferences": ["pref1", "pref2"]
}}"""


class LearningResult:
    def __init__(self):
        self.patterns: List[str] = []
        self.skills_learned: int = 0
        self.facts_stored: int = 0
        self.improvements: List[str] = []
        self.timestamp = datetime.now().isoformat()


class SelfLearner:
    """
    Autonomous self-improvement engine.

    After each learning cycle:
    - Extracts patterns from episode history
    - Identifies and stores new skills
    - Consolidates knowledge into the knowledge base
    - Generates improvement suggestions
    """

    def __init__(
        self,
        llm: LLMClient,
        episodic: EpisodicMemory,
        knowledge: KnowledgeBase,
        skills: SkillLibrary,
    ):
        self.llm = llm
        self.episodic = episodic
        self.knowledge = knowledge
        self.skills = skills
        self._learning_history: List[LearningResult] = []

    async def learn_from_episodes(
        self, episodes: List[Dict[str, Any]]
    ) -> LearningResult:
        """Main learning loop — analyze episodes and update all stores."""
        result = LearningResult()

        if not episodes:
            return result

        # Format episodes for LLM analysis
        ep_text = self._format_episodes(episodes)

        # Run extractions in parallel
        pattern_task = asyncio.create_task(self._extract_patterns(ep_text))
        knowledge_task = asyncio.create_task(self._extract_knowledge(ep_text))

        pattern_data = await pattern_task
        knowledge_data = await knowledge_task

        # Store patterns
        for p in pattern_data.get("patterns", []):
            result.patterns.append(p)
            self.knowledge.store(p, category="pattern", source="self_learning")

        # Store improvements
        result.improvements = pattern_data.get("improvements", [])
        for imp in result.improvements:
            self.knowledge.store(imp, category="improvement", source="self_learning")

        # Store knowledge gaps as learning objectives
        for gap in pattern_data.get("knowledge_gaps", []):
            self.knowledge.store(
                f"Knowledge gap: {gap}",
                category="learning_objective",
                source="self_learning",
            )

        # Store facts
        for fact in knowledge_data.get("facts", []):
            self.knowledge.store(fact, category="fact", source="self_learning")
            result.facts_stored += 1

        for insight in knowledge_data.get("insights", []):
            self.knowledge.store(insight, category="insight", source="self_learning")
            result.facts_stored += 1

        self._learning_history.append(result)
        return result

    async def extract_skills(
        self, episodes: List[Dict[str, Any]]
    ) -> int:
        """Extract and store new skills from episode history."""
        if len(episodes) < 2:
            return 0

        ep_text = self._format_episodes(episodes)
        skills_data = await self._call_llm_json(
            SKILL_EXTRACTION_PROMPT.format(episodes=ep_text)
        )

        count = 0
        for skill in skills_data.get("skills", []):
            name = skill.get("name", "")
            if name:
                self.skills.add(
                    name=name,
                    description=skill.get("description", ""),
                    trigger=skill.get("trigger", ""),
                    steps=skill.get("steps", []),
                    source="self_learning",
                )
                count += 1

        return count

    async def _extract_patterns(self, ep_text: str) -> Dict:
        return await self._call_llm_json(
            PATTERN_EXTRACTION_PROMPT.format(episodes=ep_text)
        )

    async def _extract_knowledge(self, ep_text: str) -> Dict:
        return await self._call_llm_json(
            KNOWLEDGE_EXTRACTION_PROMPT.format(episodes=ep_text)
        )

    async def _call_llm_json(self, prompt: str) -> Dict:
        """Call LLM and parse JSON response."""
        try:
            response = await self.llm.generate(
                prompt=prompt,
                temperature=0.3,  # Low temperature for structured extraction
                max_tokens=1024,
            )
            text = response.content.strip()
            # Extract JSON block if wrapped in markdown
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            return json.loads(text)
        except (json.JSONDecodeError, Exception):
            return {}

    def _format_episodes(self, episodes: List[Dict], max_episodes: int = 10) -> str:
        """Format episodes into a readable string for LLM analysis."""
        recent = episodes[-max_episodes:]
        lines = []
        for i, ep in enumerate(recent, 1):
            user = ep.get("user_input", "")[:150]
            resp = ep.get("response", "")[:200]
            lines.append(f"Episode {i}:\n  User: {user}\n  AI: {resp}")
        return "\n\n".join(lines)

    def learning_summary(self) -> Dict[str, Any]:
        """Return summary of all learning cycles."""
        return {
            "total_cycles": len(self._learning_history),
            "total_patterns": sum(len(r.patterns) for r in self._learning_history),
            "total_skills": sum(r.skills_learned for r in self._learning_history),
            "total_facts": sum(r.facts_stored for r in self._learning_history),
        }
