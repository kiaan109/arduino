"""Routes user requests to the correct OmniAI agent."""

from __future__ import annotations

from assistant_agent import AssistantAgent
from coder_agent import CodingAgent
from game_agent import GameAgent


class AIRouter:
    """Simple router wrapper used by the UI layer."""

    def __init__(self, model_name: str = "llama3.1") -> None:
        self.assistant_agent = AssistantAgent(model_name=model_name)
        self.coder_agent = CodingAgent(model_name=model_name)
        self.game_agent = GameAgent(model_name=model_name)

    def handle_chat(self, prompt: str) -> str:
        return self.assistant_agent.chat(prompt)

    def generate_app(self, prompt: str, project_name: str) -> dict:
        return self.coder_agent.generate_project(prompt=prompt, project_name=project_name)

    def generate_game(self, prompt: str, project_name: str) -> dict:
        return self.game_agent.generate_game(prompt=prompt, project_name=project_name)
