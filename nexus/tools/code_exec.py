"""
Code Executor Tool - Safe Python code execution in a restricted sandbox.
Uses subprocess isolation to prevent runaway code.
"""

import sys
import time
import tempfile
import subprocess
from typing import Optional


# Modules/patterns that are blocked for security
BLOCKED_PATTERNS = [
    "import os", "import sys", "import subprocess", "import socket",
    "__import__", "open(", "eval(", "exec(", "compile(",
    "importlib", "ctypes", "pickle", "shelve",
    "shutil.rmtree", "os.remove", "os.system", "os.popen",
]


def code_executor_tool(
    code: str,
    timeout_seconds: int = 10,
    language: str = "python",
) -> str:
    """
    Execute Python code in a subprocess sandbox.

    Args:
        code: Python code to execute
        timeout_seconds: Maximum execution time
        language: Programming language (currently only python)

    Returns:
        stdout output or error message
    """
    if not code or not isinstance(code, str):
        return "Error: No code provided"

    if language.lower() != "python":
        return f"Error: Only Python is supported (got '{language}')"

    # Security check
    code_lower = code.lower()
    for blocked in BLOCKED_PATTERNS:
        if blocked.lower() in code_lower:
            return f"Error: Blocked pattern detected: '{blocked}'"

    # Write to temp file and execute
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False
        ) as f:
            # Add safety wrapper
            safe_code = f"""
import builtins
import math
import json
import re
import datetime
from collections import Counter, defaultdict

# Restrict dangerous builtins
_safe_builtins = {{k: v for k, v in vars(builtins).items()
                   if k not in ('open', 'eval', 'exec', 'compile', '__import__')}}
__builtins__ = _safe_builtins

{code}
"""
            f.write(safe_code)
            temp_path = f.name

        start = time.monotonic()
        result = subprocess.run(
            [sys.executable, temp_path],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        elapsed = time.monotonic() - start

        output_parts = []
        if result.stdout:
            output_parts.append(result.stdout.strip())
        if result.stderr:
            # Filter out common noise
            stderr_lines = [
                l for l in result.stderr.splitlines()
                if not l.startswith("  File") or "safe_code" not in l
            ]
            if stderr_lines:
                output_parts.append(f"Stderr:\n" + "\n".join(stderr_lines[:10]))

        if not output_parts:
            return f"(Code executed successfully in {elapsed:.2f}s, no output)"

        output = "\n".join(output_parts)
        return output[:2000] + ("...[truncated]" if len(output) > 2000 else "")

    except subprocess.TimeoutExpired:
        return f"Error: Code execution timed out after {timeout_seconds}s"
    except Exception as e:
        return f"Error executing code: {e}"
    finally:
        import os
        try:
            os.unlink(temp_path)
        except Exception:
            pass
