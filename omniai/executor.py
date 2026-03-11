"""Sandboxed execution utilities for generated projects."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


class ExecutionEngine:
    """Runs generated code in a restricted project directory."""

    def __init__(self, projects_root: str = "projects", timeout: int = 20) -> None:
        self.projects_root = Path(projects_root).resolve()
        self.timeout = timeout
        self.projects_root.mkdir(parents=True, exist_ok=True)

    def _validate_path(self, project_dir: Path) -> None:
        resolved = project_dir.resolve()
        if self.projects_root not in resolved.parents and resolved != self.projects_root:
            raise ValueError("Refusing to run outside sandbox projects directory.")

    def run_python_file(self, project_dir: Path, entrypoint: str = "main.py") -> dict:
        self._validate_path(project_dir)
        entry = (project_dir / entrypoint).resolve()
        if not entry.exists():
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Entrypoint not found: {entrypoint}",
                "returncode": -1,
            }

        try:
            result = subprocess.run(
                [sys.executable, str(entry)],
                cwd=str(project_dir.resolve()),
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "success": False,
                "stdout": exc.stdout or "",
                "stderr": f"Execution timed out after {self.timeout}s",
                "returncode": -2,
            }
