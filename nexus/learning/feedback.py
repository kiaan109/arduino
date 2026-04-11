"""
Feedback Processor - Handles explicit and implicit feedback signals.
Converts feedback into learning signals for the self-learner.
"""

from typing import Optional, Dict, Any
from datetime import datetime


class FeedbackProcessor:
    """
    Processes user feedback (thumbs up/down, ratings, corrections)
    and converts them into usable training signals.
    """

    def __init__(self):
        self._feedback_log: list = []

    def process_explicit(
        self,
        episode_id: str,
        rating: float,  # 0.0 to 1.0
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process explicit user rating."""
        signal = {
            "episode_id": episode_id,
            "rating": rating,
            "comment": comment,
            "type": "explicit",
            "timestamp": datetime.now().isoformat(),
        }
        self._feedback_log.append(signal)
        return signal

    def process_implicit(
        self,
        episode_id: str,
        signal_type: str,  # "retry", "correction", "thanks", "ignored"
    ) -> float:
        """
        Convert implicit signals to scores.
        retry/correction → low score, thanks/acceptance → high score.
        """
        score_map = {
            "retry": 0.2,
            "correction": 0.3,
            "follow_up_question": 0.6,
            "thanks": 0.9,
            "accepted": 0.8,
            "ignored": 0.4,
        }
        score = score_map.get(signal_type, 0.5)
        self._feedback_log.append({
            "episode_id": episode_id,
            "rating": score,
            "type": "implicit",
            "signal": signal_type,
            "timestamp": datetime.now().isoformat(),
        })
        return score

    def get_log(self) -> list:
        return list(self._feedback_log)
