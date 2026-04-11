"""
File Operations Tools - Read and write local files safely.
Restricts access to safe directories and file types.
"""

import os
from pathlib import Path
from typing import Optional


# Allowed extensions for reading
SAFE_READ_EXTENSIONS = {
    ".txt", ".md", ".py", ".js", ".ts", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".conf", ".csv", ".html", ".css",
    ".sh", ".bat", ".c", ".cpp", ".h", ".java", ".rs", ".go",
    ".rb", ".php", ".sql", ".xml", ".log",
}


def _is_safe_path(path_str: str, for_write: bool = False) -> tuple[bool, str]:
    """Validate that a path is safe to access."""
    try:
        path = Path(path_str).expanduser().resolve()

        # Prevent reading sensitive system files
        sensitive_prefixes = [
            "/etc/shadow", "/etc/passwd", "/proc/",
            "/sys/", "/root/.ssh", "/root/.gnupg",
        ]
        path_str_lower = str(path).lower()
        for sensitive in sensitive_prefixes:
            if path_str_lower.startswith(sensitive):
                return False, f"Access denied: sensitive path"

        if for_write:
            # For writes, restrict to home dir, /tmp, and current dir
            allowed_prefixes = [
                str(Path.home()),
                "/tmp",
                str(Path.cwd()),
            ]
            if not any(str(path).startswith(p) for p in allowed_prefixes):
                return False, "Write access only allowed in home dir, /tmp, or current dir"

        return True, str(path)
    except Exception as e:
        return False, f"Invalid path: {e}"


def file_reader_tool(path: str, max_lines: int = 200) -> str:
    """
    Read contents of a local file.

    Args:
        path: File path to read
        max_lines: Maximum number of lines to return

    Returns:
        File contents as string
    """
    if not path:
        return "Error: No path provided"

    safe, resolved = _is_safe_path(path)
    if not safe:
        return f"Error: {resolved}"

    p = Path(resolved)

    if not p.exists():
        return f"Error: File not found: {resolved}"

    if not p.is_file():
        return f"Error: Not a file: {resolved}"

    # Check extension
    if p.suffix.lower() not in SAFE_READ_EXTENSIONS and p.suffix != "":
        return f"Error: Unsupported file type '{p.suffix}'. Safe types: {', '.join(sorted(SAFE_READ_EXTENSIONS))}"

    try:
        size = p.stat().st_size
        if size > 1_000_000:  # 1MB limit
            return f"Error: File too large ({size:,} bytes). Max 1MB."

        with open(p, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        if len(lines) > max_lines:
            content = "".join(lines[:max_lines])
            return f"{content}\n... [{len(lines) - max_lines} more lines truncated]"

        return "".join(lines)
    except PermissionError:
        return f"Error: Permission denied: {resolved}"
    except Exception as e:
        return f"Error reading file: {e}"


def file_writer_tool(path: str, content: str, mode: str = "write") -> str:
    """
    Write content to a local file.

    Args:
        path: File path to write
        content: Content to write
        mode: 'write' (overwrite) or 'append'

    Returns:
        Success message or error
    """
    if not path:
        return "Error: No path provided"

    safe, resolved = _is_safe_path(path, for_write=True)
    if not safe:
        return f"Error: {resolved}"

    p = Path(resolved)

    # Create parent directories if needed
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        return f"Error creating directories: {e}"

    file_mode = "a" if mode == "append" else "w"

    try:
        with open(p, file_mode, encoding="utf-8") as f:
            f.write(content)
        action = "Appended to" if mode == "append" else "Written to"
        return f"{action} {resolved} ({len(content):,} bytes)"
    except PermissionError:
        return f"Error: Permission denied: {resolved}"
    except Exception as e:
        return f"Error writing file: {e}"
