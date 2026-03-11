"""Game generation agent that creates pygame projects."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama


class GameAgent:
    """Generates playable pygame projects."""

    def __init__(self, model_name: str = "llama3.1", projects_root: str = "projects") -> None:
        self.llm = ChatOllama(model=model_name, temperature=0.2)
        self.projects_root = Path(projects_root)
        self.projects_root.mkdir(parents=True, exist_ok=True)

    def _extract_json(self, content: str) -> Dict[str, str]:
        text = content.strip()
        if "```json" in text:
            text = text.split("```json", 1)[1].split("```", 1)[0].strip()
        payload = json.loads(text)
        files = payload.get("files", payload)
        return {str(k): str(v) for k, v in files.items()}

    def _write_files(self, project_dir: Path, files: Dict[str, str]) -> None:
        for rel_path, content in files.items():
            target = (project_dir / rel_path).resolve()
            if project_dir.resolve() not in target.parents and target != project_dir.resolve():
                raise ValueError(f"Unsafe file path: {rel_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

    def generate_game(self, prompt: str, project_name: str) -> dict:
        project_dir = (self.projects_root / project_name).resolve()
        project_dir.mkdir(parents=True, exist_ok=True)

        request = (
            "Create a complete pygame project for this request:\n"
            f"{prompt}\n\n"
            "Return ONLY valid JSON:\n"
            "{\"files\": {\"main.py\": \"...\", \"README.md\": \"...\"}}\n"
            "Use keyboard controls and include win/lose/restart behavior when relevant."
        )
        messages = [
            SystemMessage(content="You are OmniAI game generator. Output strict JSON only."),
            HumanMessage(content=request),
        ]
        response = self.llm.invoke(messages)
        files = self._extract_json(str(response.content))
        self._write_files(project_dir, files)

        return {
            "project_name": project_name,
            "project_path": str(project_dir),
            "files_written": sorted(files.keys()),
            "launch_command": "python main.py",
        }
