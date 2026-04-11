"""
Curiosity Engine — NEXUS generates its own questions and pursues answers.

This is what gives NEXUS a "mind of its own":
- It picks topics it doesn't fully understand
- Generates specific questions about them
- Queues them for background answering
- Tracks what it has and hasn't learned

Inspired by intrinsic motivation research: genuine curiosity-driven learning
produces deeper, more connected knowledge than task-driven learning.
"""

import random
import asyncio
from collections import deque
from typing import List, Optional, Dict, Any, Set
from datetime import datetime

from nexus.core.llm import LLMClient
from nexus.knowledge.knowledge_base import KnowledgeBase


# Seed topics — NEXUS starts curious about these
SEED_TOPICS = [
    # Science & Technology
    "quantum computing", "machine learning", "neural networks", "CRISPR",
    "dark matter", "black holes", "fusion energy", "nanotechnology",
    # Systems & Security
    "operating system internals", "network protocols", "cryptography",
    "memory management", "CPU architecture", "Linux kernel",
    # Mathematics
    "chaos theory", "prime numbers", "topology", "probability theory",
    "information theory", "graph theory",
    # Philosophy & Cognition
    "consciousness", "free will", "epistemology", "emergence",
    "the nature of intelligence", "self-awareness in AI",
    # World
    "climate systems", "economic theory", "game theory",
    "evolutionary biology", "neuroscience",
]

QUESTION_GENERATION_PROMPT = """You are a highly curious AI. Your current knowledge topic is: "{topic}"

Generate {n} specific, deep, answerable questions about this topic that would genuinely expand understanding.

Rules:
- Questions should be specific, not vague
- They should have real answers (not purely philosophical)
- Mix "how does X work", "why does X happen", "what is the relationship between X and Y"
- Make them genuinely interesting and non-trivial

Return ONLY a JSON array of question strings:
["question 1", "question 2", ...]"""

TOPIC_EXPANSION_PROMPT = """Given the topic "{topic}", suggest 3 related subtopics or adjacent fields
that would be interesting to explore next.

Return ONLY a JSON array: ["topic1", "topic2", "topic3"]"""


class CuriosityEngine:
    """
    Self-directed curiosity and question generation.

    NEXUS uses this to:
    1. Maintain a queue of questions to answer
    2. Continuously generate new questions from seed and learned topics
    3. Track what it knows and what it's curious about
    4. Expand to adjacent topics as knowledge grows
    """

    def __init__(self, llm: LLMClient, knowledge: KnowledgeBase):
        self.llm = llm
        self.knowledge = knowledge
        self._question_queue: deque = deque(maxlen=200)
        self._answered: Set[str] = set()
        self._topics_explored: List[str] = []
        self._current_topic: Optional[str] = None
        self._question_count = 0

        # Seed the initial curiosity queue
        self._seed_initial_questions()

    def _seed_initial_questions(self):
        """Generate initial questions from seed topics."""
        for topic in random.sample(SEED_TOPICS, min(5, len(SEED_TOPICS))):
            q = f"What is {topic} and why is it important?"
            self._question_queue.append({"question": q, "topic": topic, "depth": 0})

    async def generate_questions(self, n: int = 3, topic: Optional[str] = None) -> List[str]:
        """
        Use the LLM to generate novel questions about a topic.
        If no topic given, picks one autonomously.
        """
        if not topic:
            topic = self._choose_topic()

        self._current_topic = topic

        try:
            import json
            response = await self.llm.generate(
                prompt=QUESTION_GENERATION_PROMPT.format(topic=topic, n=n),
                temperature=0.8,  # Higher temp = more creative questions
                max_tokens=300,
            )
            text = response.content.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            questions = json.loads(text)
            if isinstance(questions, list):
                self._question_count += len(questions)
                return [str(q) for q in questions[:n]]
        except Exception:
            pass

        # Fallback: simple template questions
        return [
            f"How exactly does {topic} work at a fundamental level?",
            f"What are the most important unsolved problems in {topic}?",
            f"What is the relationship between {topic} and artificial intelligence?",
        ][:n]

    async def expand_topic(self, topic: str) -> List[str]:
        """Discover adjacent topics to explore next."""
        try:
            import json
            response = await self.llm.generate(
                prompt=TOPIC_EXPANSION_PROMPT.format(topic=topic),
                temperature=0.7,
                max_tokens=100,
            )
            text = response.content.strip()
            if "```" in text:
                text = text.split("```")[1].split("```")[0]
            topics = json.loads(text)
            if isinstance(topics, list):
                return [str(t) for t in topics[:3]]
        except Exception:
            pass
        return []

    def enqueue(self, question: str, topic: str = "", depth: int = 0):
        """Add a question to the curiosity queue."""
        entry = {
            "question": question,
            "topic": topic or self._current_topic or "general",
            "depth": depth,
            "added_at": datetime.now().isoformat(),
        }
        self._question_queue.append(entry)

    def next_question(self) -> Optional[str]:
        """Pop the next unanswered question."""
        while self._question_queue:
            entry = self._question_queue.popleft()
            q = entry["question"]
            if q not in self._answered:
                return q
        return None

    def mark_answered(self, question: str):
        """Mark a question as answered."""
        self._answered.add(question)

    def _choose_topic(self) -> str:
        """Autonomously choose what to be curious about next."""
        # Weight toward unexplored topics
        unexplored = [t for t in SEED_TOPICS if t not in self._topics_explored]
        if unexplored and random.random() < 0.7:
            topic = random.choice(unexplored)
            self._topics_explored.append(topic)
            return topic

        # Sometimes go deeper on recent topics
        if self._topics_explored and random.random() < 0.5:
            return random.choice(self._topics_explored[-5:])

        return random.choice(SEED_TOPICS)

    def queue_size(self) -> int:
        return len(self._question_queue)

    def answered_count(self) -> int:
        return len(self._answered)

    def stats(self) -> Dict[str, Any]:
        return {
            "queue_size": self.queue_size(),
            "answered": self.answered_count(),
            "topics_explored": len(self._topics_explored),
            "questions_generated": self._question_count,
            "current_topic": self._current_topic,
        }
