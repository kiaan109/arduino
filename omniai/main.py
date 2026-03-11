"""Entry point for launching OmniAI Studio."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    ui_file = Path(__file__).with_name("ui.py")
    cmd = [sys.executable, "-m", "streamlit", "run", str(ui_file)]
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
