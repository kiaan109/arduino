"""
Knowledge Base - Persistent structured knowledge store.
Stores facts, insights, patterns, and learned information.
"""

import os
import json
import uuid
import hashlib
from typing import List, Dict, Optional, Any
from datetime import datetime


class KnowledgeEntry:
    def __init__(
        self,
        content: str,
        category: str = "general",
        source: str = "unknown",
        importance: float = 0.5,
    ):
        self.id = str(uuid.uuid4())[:8]
        self.content = content
        self.category = category
        self.source = source
        self.importance = importance
        self.created_at = datetime.now().isoformat()
        self.access_count = 0
        self.last_accessed = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "category": self.category,
            "source": self.source,
            "importance": self.importance,
            "created_at": self.created_at,
            "access_count": self.access_count,
            "last_accessed": self.last_accessed,
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "KnowledgeEntry":
        e = cls(
            content=d.get("content", ""),
            category=d.get("category", "general"),
            source=d.get("source", "unknown"),
            importance=d.get("importance", 0.5),
        )
        e.id = d.get("id", e.id)
        e.created_at = d.get("created_at", e.created_at)
        e.access_count = d.get("access_count", 0)
        e.last_accessed = d.get("last_accessed")
        return e


class KnowledgeBase:
    """
    Persistent structured knowledge store.
    Organizes knowledge by category with keyword search.
    Self-learning writes here; retrieval uses keyword matching.
    """

    def __init__(self, path: str = "./data/knowledge"):
        self.path = path
        os.makedirs(path, exist_ok=True)
        self._store_file = os.path.join(path, "knowledge.json")
        self._entries: List[KnowledgeEntry] = []
        self._load()

    def _load(self):
        if os.path.exists(self._store_file):
            try:
                with open(self._store_file) as f:
                    data = json.load(f)
                self._entries = [KnowledgeEntry.from_dict(d) for d in data]
            except Exception:
                self._entries = []

    def _save(self):
        try:
            with open(self._store_file, "w") as f:
                json.dump(
                    [e.to_dict() for e in self._entries[-5000:]],
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def store(
        self,
        content: str,
        category: str = "general",
        source: str = "unknown",
        importance: float = 0.5,
    ):
        """Store a knowledge entry."""
        if not content or not content.strip():
            return

        # Deduplicate by content hash
        content_hash = hashlib.md5(content.encode()).hexdigest()
        existing_hashes = {
            hashlib.md5(e.content.encode()).hexdigest()
            for e in self._entries
        }
        if content_hash in existing_hashes:
            return

        entry = KnowledgeEntry(
            content=content.strip(),
            category=category,
            source=source,
            importance=importance,
        )
        self._entries.append(entry)
        self._save()

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        top_k: int = 5,
    ) -> List[Dict]:
        """Search for relevant knowledge entries."""
        if not query:
            return []

        query_words = set(query.lower().split())
        stop_words = {"the", "a", "an", "is", "in", "on", "at", "to", "for", "of"}
        query_words -= stop_words

        results = []
        for entry in self._entries:
            if category and entry.category != category:
                continue
            content_words = set(entry.content.lower().split())
            overlap = query_words & content_words
            if overlap:
                score = len(overlap) / max(len(query_words), 1)
                score += entry.importance * 0.2  # Boost important entries
                score += min(entry.access_count * 0.01, 0.1)  # Boost frequently accessed
                results.append((score, entry))

        results.sort(key=lambda x: x[0], reverse=True)

        output = []
        for _, entry in results[:top_k]:
            entry.access_count += 1
            entry.last_accessed = datetime.now().isoformat()
            output.append({
                "content": entry.content,
                "category": entry.category,
                "type": "knowledge",
                "importance": entry.importance,
            })

        return output

    def get_by_category(self, category: str) -> List[Dict]:
        return [
            {"content": e.content, "category": e.category, "type": "knowledge"}
            for e in self._entries
            if e.category == category
        ]

    def categories(self) -> List[str]:
        return list({e.category for e in self._entries})

    def count(self) -> int:
        return len(self._entries)

    def stats(self) -> Dict:
        from collections import Counter
        cats = Counter(e.category for e in self._entries)
        return {
            "total_entries": len(self._entries),
            "categories": dict(cats.most_common(10)),
        }
