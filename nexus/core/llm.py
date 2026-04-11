"""
LLM Client - Interface to local Ollama models.
Supports streaming, model switching, and health checks.
"""

import json
import time
import asyncio
import aiohttp
import requests
from typing import Iterator, AsyncIterator, Optional, Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class LLMConfig:
    base_url: str = "http://localhost:11434"
    model: str = "llama3.2"
    fallback_models: List[str] = field(default_factory=lambda: [
        "llama3.2", "llama3.1", "llama3", "mistral", "phi3", "gemma2", "qwen2.5"
    ])
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    max_tokens: int = 4096
    context_window: int = 8192
    timeout: int = 120
    stream: bool = True


@dataclass
class LLMResponse:
    content: str
    model: str
    tokens_used: int = 0
    latency_ms: float = 0.0
    done: bool = True


class LLMClient:
    """
    Async-capable LLM client for Ollama.
    Handles model selection, streaming, retries, and token counting.
    """

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self.active_model: Optional[str] = None
        self._session: Optional[aiohttp.ClientSession] = None
        self._total_tokens = 0
        self._call_count = 0

    # ------------------------------------------------------------------ #
    #  Lifecycle
    # ------------------------------------------------------------------ #

    async def start(self):
        """Initialize and auto-select best available model."""
        self._session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        )
        self.active_model = await self._pick_model()

    async def stop(self):
        if self._session:
            await self._session.close()

    # ------------------------------------------------------------------ #
    #  Model management
    # ------------------------------------------------------------------ #

    async def _pick_model(self) -> str:
        """Return the first available model from the preference list."""
        available = await self.list_models()
        available_names = {m.lower() for m in available}

        # Try preferred model first
        if self.config.model.lower() in available_names:
            return self.config.model

        # Walk fallback list
        for candidate in self.config.fallback_models:
            for avail in available:
                if candidate.lower() in avail.lower():
                    return avail

        # Last resort: whatever is installed
        if available:
            return available[0]

        raise RuntimeError(
            "No Ollama models found. Run: ollama pull llama3.2"
        )

    async def list_models(self) -> List[str]:
        """Return list of installed Ollama model names."""
        try:
            async with self._session.get(
                f"{self.config.base_url}/api/tags"
            ) as resp:
                data = await resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    async def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama registry."""
        try:
            async with self._session.post(
                f"{self.config.base_url}/api/pull",
                json={"name": model_name, "stream": False},
            ) as resp:
                return resp.status == 200
        except Exception:
            return False

    # ------------------------------------------------------------------ #
    #  Generation
    # ------------------------------------------------------------------ #

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> LLMResponse:
        """Single-shot generation (non-streaming)."""
        t0 = time.monotonic()
        payload = self._build_payload(
            prompt, system, temperature, max_tokens, stream=False
        )

        try:
            async with self._session.post(
                f"{self.config.base_url}/api/generate", json=payload
            ) as resp:
                data = await resp.json()
                content = data.get("response", "")
                tokens = data.get("eval_count", 0)
                self._total_tokens += tokens
                self._call_count += 1
                return LLMResponse(
                    content=content,
                    model=self.active_model,
                    tokens_used=tokens,
                    latency_ms=(time.monotonic() - t0) * 1000,
                )
        except Exception as e:
            return LLMResponse(
                content=f"[LLM Error: {e}]",
                model=self.active_model or "unknown",
            )

    async def generate_stream(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> AsyncIterator[str]:
        """Streaming token-by-token generation."""
        payload = self._build_payload(prompt, system, temperature, stream=True)

        try:
            async with self._session.post(
                f"{self.config.base_url}/api/generate", json=payload
            ) as resp:
                async for line in resp.content:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        token = chunk.get("response", "")
                        if token:
                            yield token
                        if chunk.get("done", False):
                            self._call_count += 1
                            break
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            yield f"[Stream Error: {e}]"

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        stream: bool = False,
    ) -> LLMResponse:
        """Chat-format generation (OpenAI-style messages)."""
        t0 = time.monotonic()
        payload: Dict[str, Any] = {
            "model": self.active_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature or self.config.temperature,
                "top_p": self.config.top_p,
                "top_k": self.config.top_k,
                "num_predict": self.config.max_tokens,
            },
        }
        if system:
            payload["system"] = system

        try:
            async with self._session.post(
                f"{self.config.base_url}/api/chat", json=payload
            ) as resp:
                data = await resp.json()
                msg = data.get("message", {})
                content = msg.get("content", "")
                tokens = data.get("eval_count", 0)
                self._total_tokens += tokens
                self._call_count += 1
                return LLMResponse(
                    content=content,
                    model=self.active_model,
                    tokens_used=tokens,
                    latency_ms=(time.monotonic() - t0) * 1000,
                )
        except Exception as e:
            return LLMResponse(
                content=f"[Chat Error: {e}]",
                model=self.active_model or "unknown",
            )

    async def embed(self, text: str) -> List[float]:
        """Get embedding vector for text using Ollama."""
        try:
            payload = {"model": self.active_model, "prompt": text}
            async with self._session.post(
                f"{self.config.base_url}/api/embeddings", json=payload
            ) as resp:
                data = await resp.json()
                return data.get("embedding", [])
        except Exception:
            return []

    # ------------------------------------------------------------------ #
    #  Health
    # ------------------------------------------------------------------ #

    async def health_check(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            async with self._session.get(
                f"{self.config.base_url}/api/tags",
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                return resp.status == 200
        except Exception:
            return False

    def stats(self) -> Dict[str, Any]:
        return {
            "model": self.active_model,
            "total_calls": self._call_count,
            "total_tokens": self._total_tokens,
        }

    # ------------------------------------------------------------------ #
    #  Helpers
    # ------------------------------------------------------------------ #

    def _build_payload(
        self,
        prompt: str,
        system: Optional[str],
        temperature: Optional[float],
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": self.active_model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature or self.config.temperature,
                "top_p": self.config.top_p,
                "top_k": self.config.top_k,
                "num_predict": max_tokens or self.config.max_tokens,
                "num_ctx": self.config.context_window,
            },
        }
        if system:
            payload["system"] = system
        return payload
