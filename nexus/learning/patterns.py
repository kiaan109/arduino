"""
Pattern Recognizer - Identifies recurring patterns in user queries
to enable proactive assistance and faster responses.
"""

import re
from collections import Counter, defaultdict
from typing import List, Dict, Tuple, Optional


class PatternRecognizer:
    """
    Detects patterns in conversation history:
    - Topic clusters
    - Question types
    - User vocabulary
    - Time-of-day preferences
    """

    def __init__(self):
        self._topic_counter: Counter = Counter()
        self._question_types: Counter = Counter()
        self._user_words: Counter = Counter()

    def process(self, user_input: str):
        """Process a new user message to update pattern stats."""
        # Classify question type
        qtype = self._classify_question(user_input)
        self._question_types[qtype] += 1

        # Extract topic keywords
        words = re.findall(r'\b[a-zA-Z]{4,}\b', user_input.lower())
        stop_words = {
            "this", "that", "with", "from", "have", "been", "will",
            "what", "when", "where", "which", "there", "their", "they",
            "your", "about", "could", "would", "should", "tell", "help",
        }
        meaningful = [w for w in words if w not in stop_words]
        self._topic_counter.update(meaningful)

    def _classify_question(self, text: str) -> str:
        lower = text.lower().strip()
        if lower.startswith(("how", "explain", "describe")):
            return "how_to"
        elif lower.startswith(("what", "define", "what is")):
            return "definition"
        elif lower.startswith(("why", "reason", "cause")):
            return "reasoning"
        elif lower.startswith(("create", "build", "write", "make", "generate")):
            return "creation"
        elif lower.startswith(("fix", "debug", "error", "problem", "issue")):
            return "debugging"
        elif lower.startswith(("compare", "difference", "vs", "better")):
            return "comparison"
        elif "?" in text:
            return "question"
        else:
            return "statement"

    def top_topics(self, n: int = 10) -> List[Tuple[str, int]]:
        return self._topic_counter.most_common(n)

    def top_question_types(self) -> Dict[str, int]:
        return dict(self._question_types)

    def dominant_type(self) -> str:
        if not self._question_types:
            return "unknown"
        return self._question_types.most_common(1)[0][0]

    def summary(self) -> Dict:
        return {
            "top_topics": self.top_topics(5),
            "question_types": self.top_question_types(),
            "dominant_question_type": self.dominant_type(),
        }
