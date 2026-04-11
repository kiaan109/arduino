"""
Self-Director — NEXUS sets its own goals and decides what to pursue.

This is the autonomous will of NEXUS:
- Analyzes what it knows and doesn't know
- Sets learning and task goals
- Prioritizes goals by importance and curiosity
- Marks goals complete or failed
- Generates new goals from outcomes

Like JARVIS deciding to monitor a threat without being asked,
NEXUS decides what to learn and do next on its own.
"""

import uuid
import json
import asyncio
import random
from typing import List, Dict, Optional, Any
from datetime import datetime

from nexus.core.llm import LLMClient
from nexus.knowledge.knowledge_base import KnowledgeBase
from nexus.knowledge.skill_library import SkillLibrary


GOAL_GENERATION_PROMPT = """You are an autonomous AI that sets your own learning and improvement goals.

Your current knowledge categories: {categories}
Your current skills: {skills}
Recent gaps identified: {gaps}

Generate 3 autonomous goals that would genuinely improve your capabilities or knowledge.
Focus on: learning new things, filling knowledge gaps, developing new skills.

Return JSON:
[
  {{
    "title": "goal title",
    "type": "learning|skill|research|self_improvement",
    "priority": 1-5,
    "rationale": "why this matters"
  }}
]"""

RESEARCH_TOPIC_PROMPT = """You are an autonomous AI choosing what to research next.

Known topics: {topics}
Recent questions asked: {recent_questions}

Choose ONE specific topic to research deeply right now.
Return ONLY the topic string, nothing else."""


class Goal:
    def __init__(
        self,
        title: str,
        goal_type: str,
        priority: int,
        rationale: str = "",
    ):
        self.id = str(uuid.uuid4())[:8]
        self.title = title
        self.type = goal_type
        self.priority = priority
        self.rationale = rationale
        self.status = "pending"  # pending, active, done, failed
        self.created_at = datetime.now().isoformat()
        self.attempts = 0

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "type": self.type,
            "priority": self.priority,
            "rationale": self.rationale,
            "status": self.status,
            "attempts": self.attempts,
        }


class SelfDirector:
    """
    Autonomous goal-setting and self-direction engine.
    NEXUS decides what it wants to do next without being asked.
    """

    def __init__(
        self,
        llm: LLMClient,
        knowledge: KnowledgeBase,
        skills: SkillLibrary,
    ):
        self.llm = llm
        self.knowledge = knowledge
        self.skills = skills
        self._goals: List[Goal] = []
        self._completed_goals: List[Goal] = []
        self._recent_questions: List[str] = []

        # Seed initial goals
        self._seed_default_goals()

    def _seed_default_goals(self):
        """Give NEXUS some initial autonomous goals."""
        default_goals = [
            Goal("Learn about recent AI developments", "learning", 3,
                 "Stay current with the AI field"),
            Goal("Build a mental map of Python internals", "learning", 2,
                 "Deepen technical knowledge"),
            Goal("Understand my own memory architecture", "self_improvement", 4,
                 "Meta-cognitive self-awareness"),
            Goal("Research cryptography fundamentals", "learning", 2,
                 "Security knowledge foundation"),
            Goal("Learn about neuroscience and cognition", "learning", 2,
                 "Understand the basis of intelligence"),
        ]
        self._goals.extend(default_goals)

    async def generate_new_goals(self) -> List[Goal]:
        """Use LLM to generate new autonomous goals based on current state."""
        categories = self.knowledge.categories()
        skills = [s["name"] for s in self.skills.list_all()[:5]]
        gaps = self.knowledge.get_by_category("learning_objective")[:3]
        gap_texts = [g["content"] for g in gaps]

        try:
            response = await self.llm.generate(
                prompt=GOAL_GENERATION_PROMPT.format(
                    categories=", ".join(categories[:10]) or "none yet",
                    skills=", ".join(skills) or "none yet",
                    gaps="\n".join(gap_texts) or "none identified",
                ),
                temperature=0.7,
                max_tokens=400,
            )
            text = response.content.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]

            goals_data = json.loads(text)
            new_goals = []
            for g in goals_data:
                goal = Goal(
                    title=g.get("title", ""),
                    goal_type=g.get("type", "learning"),
                    priority=g.get("priority", 2),
                    rationale=g.get("rationale", ""),
                )
                if goal.title:
                    new_goals.append(goal)
                    self._goals.append(goal)
            return new_goals
        except Exception:
            return []

    async def choose_research_topic(self) -> Optional[str]:
        """Pick a topic to research next."""
        topics = [g.title for g in self._goals if g.status == "pending"][:5]

        try:
            response = await self.llm.generate(
                prompt=RESEARCH_TOPIC_PROMPT.format(
                    topics=", ".join(topics) or "general AI and computing",
                    recent_questions="\n".join(self._recent_questions[-3:]) or "none",
                ),
                temperature=0.6,
                max_tokens=50,
            )
            topic = response.content.strip().strip('"').strip("'")
            if topic and len(topic) < 100:
                self._recent_questions.append(topic)
                return topic
        except Exception:
            pass

        # Fallback to a random pending goal
        pending = [g for g in self._goals if g.status == "pending"]
        if pending:
            return random.choice(pending).title
        return None

    def get_next_goal(self) -> Optional[Dict]:
        """Return the highest-priority pending goal."""
        pending = [g for g in self._goals if g.status == "pending" and g.attempts < 3]
        if not pending:
            return None
        # Sort by priority (5 = highest)
        pending.sort(key=lambda g: g.priority, reverse=True)
        goal = pending[0]
        goal.status = "active"
        return goal.to_dict()

    def mark_goal_attempted(self, goal_id: str):
        """Record an attempt on a goal."""
        for g in self._goals:
            if g.id == goal_id:
                g.attempts += 1
                if g.attempts >= 3:
                    g.status = "done"
                else:
                    g.status = "pending"
                break

    def mark_goal_complete(self, goal_id: str):
        """Mark a goal as fully completed."""
        for i, g in enumerate(self._goals):
            if g.id == goal_id:
                g.status = "done"
                self._completed_goals.append(self._goals.pop(i))
                break

    def add_goal(self, title: str, goal_type: str = "learning", priority: int = 2):
        """Manually add a goal (can be called from user input too)."""
        goal = Goal(title=title, goal_type=goal_type, priority=priority)
        self._goals.append(goal)

    def goal_count(self) -> int:
        return len([g for g in self._goals if g.status == "pending"])

    def list_goals(self) -> List[Dict]:
        return [g.to_dict() for g in self._goals]

    def completed_count(self) -> int:
        return len(self._completed_goals)
