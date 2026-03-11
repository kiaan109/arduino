"""Coding agent for generating and auto-fixing Python apps."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from executor import ExecutionEngine


class CodingAgent:
    """Generates Python project files, executes, and retries fixes on errors."""

    def __init__(self, model_name: str = "llama3.1", projects_root: str = "projects") -> None:
        self.llm = ChatOllama(model=model_name, temperature=0.1)
        self.projects_root = Path(projects_root)
        self.projects_root.mkdir(parents=True, exist_ok=True)
        self.executor = ExecutionEngine(projects_root=projects_root)

    def _extract_json(self, content: str) -> Dict[str, str]:
        text = content.strip()
        if "```json" in text:
            text = text.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in text:
            text = text.split("```", 1)[1].split("```", 1)[0].strip()
        payload = json.loads(text)
        files = payload.get("files", payload)
        if not isinstance(files, dict):
            raise ValueError("Model output must be a JSON object mapping file paths to content")
        return {str(k): str(v) for k, v in files.items()}

    def _write_files(self, project_dir: Path, files: Dict[str, str]) -> None:
        for rel_path, content in files.items():
            target = (project_dir / rel_path).resolve()
            if project_dir.resolve() not in target.parents and target != project_dir.resolve():
                raise ValueError(f"Unsafe path outside project: {rel_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

    def _prompt_for_project(self, user_prompt: str) -> str:
        return (
            "Generate a complete Python project from this request:\n"
            f"{user_prompt}\n\n"
            "Return ONLY valid JSON with this structure:\n"
            "{\"files\": {\"main.py\": \"...\", \"README.md\": \"...\"}}\n"
            "Ensure runnable code and include all required local files."
        )

    def _prompt_for_fix(self, user_prompt: str, files: Dict[str, str], error_output: str) -> str:
        return (
            "Fix this generated Python project.\n"
            f"Original request: {user_prompt}\n"
            f"Current files JSON: {json.dumps(files)}\n"
            f"Runtime error:\n{error_output}\n\n"
            "Return ONLY valid JSON in {\"files\": {...}} with corrected full file contents."
        )

    def generate_project(self, prompt: str, project_name: str, max_fix_loops: int = 2) -> dict:
        project_dir = (self.projects_root / project_name).resolve()
        project_dir.mkdir(parents=True, exist_ok=True)

        messages = [
            SystemMessage(
                content=(
                    "You are OmniAI Studio Coding Agent. "
                    "Output strictly valid JSON only."
                )
            ),
            HumanMessage(content=self._prompt_for_project(prompt)),
        ]
        initial = self.llm.invoke(messages)
        files = self._extract_json(str(initial.content))
        self._write_files(project_dir, files)

        run_result = self.executor.run_python_file(project_dir)
        loops = 0

        while not run_result["success"] and loops < max_fix_loops:
            loops += 1
            fix_messages = [
                SystemMessage(content="Return valid JSON only."),
                HumanMessage(content=self._prompt_for_fix(prompt, files, run_result["stderr"])),
            ]
            fixed = self.llm.invoke(fix_messages)
            files = self._extract_json(str(fixed.content))
            self._write_files(project_dir, files)
            run_result = self.executor.run_python_file(project_dir)

        return {
            "project_name": project_name,
            "project_path": str(project_dir),
            "run_result": run_result,
            "fix_attempts": loops,
            "files_written": sorted(files.keys()),
        }
