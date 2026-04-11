"""
Working Memory - Short-term in-memory conversation buffer.
Manages the active conversation window with token-aware truncation.
"""

from collections import deque
from typing import List, Dict, Optional
from datetime import datetime


class WorkingMemory:
    """
    Manages the current conversation context window.
    Automatically trims old turns when the window fills.
    """

    def __init__(self, max_turns: int = 20):
        self.max_turns = max_turns
        self._messages: deque = deque()
        self._context_notes: List[str] = []  # Injected summaries/context

    def add(self, role: str, content: str, metadata: Optional[Dict] = None):
        """Add a message to working memory."""
        entry = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
        }
        self._messages.append(entry)

        # Trim if over limit
        while len(self._messages) > self.max_turns * 2:
            self._messages.popleft()

    def add_context(self, note: str):
        """Inject a context note (prior session info, etc.)."""
        self._context_notes.append(note)
        if len(self._context_notes) > 5:
            self._context_notes.pop(0)

    def to_messages(self) -> List[Dict[str, str]]:
        """Return messages in chat format."""
        return [
            {"role": m["role"], "content": m["content"]}
            for m in self._messages
        ]

    def get_history(self, last_n: Optional[int] = None) -> List[Dict]:
        """Return raw message history."""
        msgs = list(self._messages)
        if last_n:
            msgs = msgs[-last_n:]
        return msgs

    def last_assistant_message(self) -> str:
        """Get the most recent assistant response."""
        for msg in reversed(self._messages):
            if msg["role"] == "assistant":
                return msg["content"]
        return ""

    def last_user_message(self) -> str:
        """Get the most recent user message."""
        for msg in reversed(self._messages):
            if msg["role"] == "user":
                return msg["content"]
        return ""

    def format_for_prompt(self, last_n: int = 6) -> str:
        """Format recent turns as a readable string for injection."""
        msgs = list(self._messages)[-last_n:]
        lines = []
        for m in msgs:
            role = "You" if m["role"] == "assistant" else "User"
            lines.append(f"{role}: {m['content'][:300]}")
        return "\n".join(lines)

    def clear(self):
        """Reset working memory."""
        self._messages.clear()

    def summarize(self) -> str:
        """Return a brief summary of current context."""
        total = len(self._messages)
        user_msgs = sum(1 for m in self._messages if m["role"] == "user")
        return f"{total} messages ({user_msgs} user turns)"

    def __len__(self) -> int:
        return len(self._messages)
