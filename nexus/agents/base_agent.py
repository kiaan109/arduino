"""
Base Agent - Abstract base class for all NEXUS agents.
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from nexus.core.llm import LLMClient


class BaseAgent(ABC):
    """Base class for all specialized agents."""

    def __init__(self, llm: LLMClient, name: str = "agent"):
        self.llm = llm
        self.name = name

    async def _json_call(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> Dict[str, Any]:
        """Make an LLM call expecting JSON output."""
        try:
            response = await self.llm.generate(
                prompt=prompt,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            text = response.content.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            return json.loads(text)
        except Exception:
            return {}

    async def _text_call(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        """Make an LLM call expecting plain text."""
        response = await self.llm.generate(
            prompt=prompt,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content.strip()
