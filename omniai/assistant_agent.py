"""Assistant agent for Q&A and code explanation."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama


class AssistantAgent:
    """General-purpose local assistant backed by Ollama."""

    def __init__(self, model_name: str = "llama3.1", temperature: float = 0.2) -> None:
        self.llm = ChatOllama(model=model_name, temperature=temperature)
        self.system_prompt = (
            "You are OmniAI Studio Assistant. "
            "Provide accurate, practical, and concise help. "
            "When explaining code, include step-by-step reasoning and improvements."
        )

    def chat(self, prompt: str) -> str:
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt.strip()),
        ]
        response = self.llm.invoke(messages)
        return response.content if isinstance(response.content, str) else str(response.content)
