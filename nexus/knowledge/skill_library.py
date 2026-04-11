"""
Skill Library - Stores and retrieves reusable procedural skills.
Skills are learned from successful task executions.
"""

import os
import json
import uuid
from typing import List, Dict, Optional, Any
from datetime import datetime


class Skill:
    def __init__(
        self,
        name: str,
        description: str,
        trigger: str,
        steps: List[str],
        source: str = "self_learning",
        success_rate: float = 1.0,
    ):
        self.id = str(uuid.uuid4())[:8]
        self.name = name
        self.description = description
        self.trigger = trigger  # When to use this skill
        self.steps = steps
        self.source = source
        self.success_rate = success_rate
        self.use_count = 0
        self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "trigger": self.trigger,
            "steps": self.steps,
            "source": self.source,
            "success_rate": self.success_rate,
            "use_count": self.use_count,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "Skill":
        s = cls(
            name=d.get("name", ""),
            description=d.get("description", ""),
            trigger=d.get("trigger", ""),
            steps=d.get("steps", []),
            source=d.get("source", "self_learning"),
            success_rate=d.get("success_rate", 1.0),
        )
        s.id = d.get("id", s.id)
        s.use_count = d.get("use_count", 0)
        s.created_at = d.get("created_at", s.created_at)
        return s

    def to_knowledge_entry(self) -> str:
        steps_text = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(self.steps))
        return (
            f"Skill: {self.name}\n"
            f"Trigger: {self.trigger}\n"
            f"Steps:\n{steps_text}"
        )


class SkillLibrary:
    """
    Library of reusable procedural skills.
    Skills are learned from successful task executions and
    retrieved by semantic similarity to current task.
    """

    def __init__(self, path: str = "./data/skills"):
        self.path = path
        os.makedirs(path, exist_ok=True)
        self._skills_file = os.path.join(path, "skills.json")
        self._skills: Dict[str, Skill] = {}
        self._load()

    def _load(self):
        if os.path.exists(self._skills_file):
            try:
                with open(self._skills_file) as f:
                    data = json.load(f)
                self._skills = {
                    d["name"]: Skill.from_dict(d) for d in data
                }
            except Exception:
                self._skills = {}

    def _save(self):
        try:
            with open(self._skills_file, "w") as f:
                json.dump(
                    [s.to_dict() for s in self._skills.values()],
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def add(
        self,
        name: str,
        description: str,
        trigger: str,
        steps: List[str],
        source: str = "self_learning",
    ) -> Skill:
        """Add or update a skill."""
        if name in self._skills:
            # Update existing skill
            skill = self._skills[name]
            skill.description = description
            skill.trigger = trigger
            skill.steps = steps
        else:
            skill = Skill(
                name=name,
                description=description,
                trigger=trigger,
                steps=steps,
                source=source,
            )
            self._skills[name] = skill

        self._save()
        return skill

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def find_relevant(self, query: str, top_k: int = 3) -> List[Dict]:
        """Find skills relevant to the given query."""
        if not query:
            return []

        query_words = set(query.lower().split())
        results = []

        for skill in self._skills.values():
            # Match against trigger and description
            skill_text = f"{skill.trigger} {skill.description} {skill.name}".lower()
            skill_words = set(skill_text.split())
            overlap = query_words & skill_words
            if overlap:
                score = len(overlap) / max(len(query_words), 1)
                score += skill.success_rate * 0.2
                results.append((score, skill))

        results.sort(key=lambda x: x[0], reverse=True)

        output = []
        for _, skill in results[:top_k]:
            skill.use_count += 1
            output.append({
                "content": skill.to_knowledge_entry(),
                "type": "skill",
                "name": skill.name,
            })

        return output

    def list_all(self) -> List[Dict]:
        return [
            {
                "name": s.name,
                "description": s.description,
                "trigger": s.trigger,
                "use_count": s.use_count,
                "success_rate": s.success_rate,
            }
            for s in self._skills.values()
        ]

    def count(self) -> int:
        return len(self._skills)

    def record_outcome(self, skill_name: str, success: bool):
        """Update skill success rate based on usage outcome."""
        skill = self._skills.get(skill_name)
        if skill:
            # Exponential moving average
            alpha = 0.1
            skill.success_rate = (1 - alpha) * skill.success_rate + alpha * (1.0 if success else 0.0)
            self._save()
