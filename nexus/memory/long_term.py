"""
Long-Term Memory - Persistent vector database using ChromaDB.
Stores and retrieves memories by semantic similarity.
"""

import os
import uuid
import json
import hashlib
from typing import List, Dict, Optional, Any
from datetime import datetime

try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False

try:
    from sentence_transformers import SentenceTransformer
    HAS_ST = True
except ImportError:
    HAS_ST = False


class LongTermMemory:
    """
    Vector-based long-term memory.
    Falls back to JSON file storage if ChromaDB is unavailable.
    """

    def __init__(self, db_path: str = "./data/memories"):
        self.db_path = db_path
        os.makedirs(db_path, exist_ok=True)
        self._client = None
        self._collection = None
        self._fallback_path = os.path.join(db_path, "memories.json")
        self._fallback_store: List[Dict] = []
        self._embedder = None
        self._use_chroma = False

    async def initialize(self):
        """Set up ChromaDB and embedding model."""
        if HAS_CHROMA:
            try:
                self._client = chromadb.PersistentClient(
                    path=self.db_path,
                    settings=Settings(anonymized_telemetry=False),
                )
                self._collection = self._client.get_or_create_collection(
                    name="nexus_memories",
                    metadata={"hnsw:space": "cosine"},
                )
                self._use_chroma = True
            except Exception:
                self._use_chroma = False

        if HAS_ST and not self._embedder:
            try:
                self._embedder = SentenceTransformer(
                    "all-MiniLM-L6-v2", device="cpu"
                )
            except Exception:
                self._embedder = None

        # Load fallback store
        if not self._use_chroma:
            self._load_fallback()

    def _load_fallback(self):
        if os.path.exists(self._fallback_path):
            try:
                with open(self._fallback_path) as f:
                    self._fallback_store = json.load(f)
            except Exception:
                self._fallback_store = []

    def _save_fallback(self):
        try:
            with open(self._fallback_path, "w") as f:
                json.dump(self._fallback_store[-2000:], f, indent=2)
        except Exception:
            pass

    def _embed(self, text: str) -> Optional[List[float]]:
        if self._embedder:
            try:
                return self._embedder.encode(text).tolist()
            except Exception:
                pass
        return None

    def _text_similarity(self, query: str, text: str) -> float:
        """Simple keyword-based similarity for fallback."""
        query_words = set(query.lower().split())
        text_words = set(text.lower().split())
        if not query_words:
            return 0.0
        overlap = query_words & text_words
        return len(overlap) / len(query_words)

    async def store(self, text: str, metadata: Optional[Dict] = None):
        """Store a memory entry."""
        if not text.strip():
            return

        doc_id = hashlib.md5(
            f"{text[:100]}{datetime.now().isoformat()}".encode()
        ).hexdigest()

        meta = {
            "timestamp": datetime.now().isoformat(),
            "type": "general",
            **(metadata or {}),
        }

        if self._use_chroma and self._collection:
            embedding = self._embed(text)
            try:
                kwargs: Dict[str, Any] = {
                    "documents": [text],
                    "ids": [doc_id],
                    "metadatas": [meta],
                }
                if embedding:
                    kwargs["embeddings"] = [embedding]
                self._collection.add(**kwargs)
                return
            except Exception:
                pass

        # Fallback
        self._fallback_store.append({
            "id": doc_id,
            "content": text,
            "metadata": meta,
        })
        self._save_fallback()

    async def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search for semantically similar memories."""
        if not query.strip():
            return []

        if self._use_chroma and self._collection:
            try:
                count = self._collection.count()
                if count == 0:
                    return []
                embedding = self._embed(query)
                kwargs: Dict[str, Any] = {
                    "query_texts": [query],
                    "n_results": min(top_k, count),
                }
                if embedding:
                    kwargs = {
                        "query_embeddings": [embedding],
                        "n_results": min(top_k, count),
                    }
                results = self._collection.query(**kwargs)
                docs = results.get("documents", [[]])[0]
                metas = results.get("metadatas", [[]])[0]
                return [
                    {"content": doc, "type": meta.get("type", "memory"), **meta}
                    for doc, meta in zip(docs, metas)
                ]
            except Exception:
                pass

        # Fallback: keyword search
        scored = [
            (self._text_similarity(query, m["content"]), m)
            for m in self._fallback_store
        ]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"content": m["content"], "type": m["metadata"].get("type", "memory")}
            for _, m in scored[:top_k]
            if _ > 0
        ]

    async def forget(self, older_than_days: int = 30):
        """Remove old low-importance memories."""
        if self._use_chroma and self._collection:
            # ChromaDB doesn't support time-based deletion directly;
            # would need a scheduled cleanup job
            pass
        else:
            from datetime import timedelta
            cutoff = (datetime.now() - timedelta(days=older_than_days)).isoformat()
            self._fallback_store = [
                m for m in self._fallback_store
                if m.get("metadata", {}).get("timestamp", "") > cutoff
            ]
            self._save_fallback()

    def count(self) -> int:
        if self._use_chroma and self._collection:
            try:
                return self._collection.count()
            except Exception:
                pass
        return len(self._fallback_store)
