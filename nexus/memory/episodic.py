"""
Episodic Memory - Stores full interaction episodes with context.
This is the raw experience log that the self-learner trains on.
"""

import os
import json
import uuid
from typing import List, Dict, Optional, Any
from datetime import datetime


class Episode:
    """A single interaction episode."""

    def __init__(
        self,
        user_input: str,
        response: str,
        session_id: str,
        turn: int,
        latency_ms: float = 0.0,
        feedback: Optional[float] = None,
        metadata: Optional[Dict] = None,
    ):
        self.id = str(uuid.uuid4())
        self.user_input = user_input
        self.response = response
        self.session_id = session_id
        self.turn = turn
        self.latency_ms = latency_ms
        self.feedback = feedback  # 0.0-1.0 quality score
        self.metadata = metadata or {}
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_input": self.user_input,
            "response": self.response,
            "session_id": self.session_id,
            "turn": self.turn,
            "latency_ms": self.latency_ms,
            "feedback": self.feedback,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "Episode":
        ep = cls(
            user_input=d.get("user_input", ""),
            response=d.get("response", ""),
            session_id=d.get("session_id", ""),
            turn=d.get("turn", 0),
            latency_ms=d.get("latency_ms", 0.0),
            feedback=d.get("feedback"),
            metadata=d.get("metadata", {}),
        )
        ep.id = d.get("id", ep.id)
        ep.timestamp = d.get("timestamp", ep.timestamp)
        return ep


class EpisodicMemory:
    """
    Persistent storage for interaction episodes.
    Saves to JSONL for easy streaming/processing.
    Supports retrieval by session, recency, and quality.
    """

    def __init__(self, path: str = "./data/experiences"):
        self.path = path
        os.makedirs(path, exist_ok=True)
        self._episodes_file = os.path.join(path, "episodes.jsonl")
        self._index: Dict[str, List[int]] = {}  # session_id -> line numbers
        self._episode_count = 0

    async def store(
        self,
        user_input: str,
        response: str,
        session_id: str,
        turn: int,
        latency_ms: float = 0.0,
        metadata: Optional[Dict] = None,
    ):
        """Store an episode to disk."""
        ep = Episode(
            user_input=user_input,
            response=response,
            session_id=session_id,
            turn=turn,
            latency_ms=latency_ms,
            metadata=metadata or {},
        )
        try:
            with open(self._episodes_file, "a") as f:
                f.write(json.dumps(ep.to_dict()) + "\n")
            self._episode_count += 1
        except Exception:
            pass

    async def get_recent(self, n: int = 10) -> List[Dict]:
        """Return the N most recent episodes."""
        episodes = self._read_all()
        return [ep.to_dict() for ep in episodes[-n:]]

    async def get_session(self, session_id: str) -> List[Dict]:
        """Return all episodes from a specific session."""
        episodes = self._read_all()
        return [
            ep.to_dict()
            for ep in episodes
            if ep.session_id == session_id
        ]

    async def get_high_quality(self, min_feedback: float = 0.8, limit: int = 50) -> List[Dict]:
        """Return high-feedback episodes for training."""
        episodes = self._read_all()
        good = [
            ep.to_dict()
            for ep in episodes
            if ep.feedback is not None and ep.feedback >= min_feedback
        ]
        return good[-limit:]

    async def set_feedback(self, episode_id: str, feedback: float):
        """Update feedback score for an episode (requires rewrite)."""
        episodes = self._read_all()
        for ep in episodes:
            if ep.id == episode_id:
                ep.feedback = feedback
        self._rewrite(episodes)

    def _read_all(self) -> List[Episode]:
        if not os.path.exists(self._episodes_file):
            return []
        episodes = []
        try:
            with open(self._episodes_file) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            d = json.loads(line)
                            episodes.append(Episode.from_dict(d))
                        except json.JSONDecodeError:
                            continue
        except Exception:
            pass
        return episodes

    def _rewrite(self, episodes: List[Episode]):
        try:
            with open(self._episodes_file, "w") as f:
                for ep in episodes:
                    f.write(json.dumps(ep.to_dict()) + "\n")
        except Exception:
            pass

    def count(self) -> int:
        if not os.path.exists(self._episodes_file):
            return 0
        try:
            with open(self._episodes_file) as f:
                return sum(1 for line in f if line.strip())
        except Exception:
            return 0
