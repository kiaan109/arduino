"""
Task Scheduler — Cron-like scheduling for autonomous background tasks.
Each task runs on a fixed interval without any user trigger.
"""

import time
from typing import Dict, List, Callable, Any, Optional
from datetime import datetime


class ScheduledTask:
    def __init__(
        self,
        name: str,
        fn: Callable,
        interval_seconds: int,
        priority: int = 1,
    ):
        self.name = name
        self.fn = fn
        self.interval = interval_seconds
        self.priority = priority
        self.last_run: Optional[float] = None
        self.run_count = 0
        self.error_count = 0

    def is_due(self) -> bool:
        if self.last_run is None:
            return True
        return (time.monotonic() - self.last_run) >= self.interval

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "interval_seconds": self.interval,
            "priority": self.priority,
            "run_count": self.run_count,
            "next_run_in": max(
                0,
                int(self.interval - (time.monotonic() - (self.last_run or 0)))
            ),
        }


class TaskScheduler:
    """
    Simple interval-based task scheduler.
    No cron syntax needed — just register a function with an interval.
    """

    def __init__(self):
        self._tasks: Dict[str, ScheduledTask] = {}

    def every(
        self,
        seconds: int,
        name: str,
        fn: Callable,
        priority: int = 1,
    ):
        """Register a task to run every N seconds."""
        self._tasks[name] = ScheduledTask(
            name=name,
            fn=fn,
            interval_seconds=seconds,
            priority=priority,
        )

    def get_due(self) -> List[Dict]:
        """Return all tasks that are due to run, sorted by priority."""
        due = [t for t in self._tasks.values() if t.is_due()]
        due.sort(key=lambda t: t.priority)
        return [{"name": t.name, "fn": t.fn} for t in due]

    def mark_done(self, name: str):
        """Record that a task just completed."""
        task = self._tasks.get(name)
        if task:
            task.last_run = time.monotonic()
            task.run_count += 1

    def task_count(self) -> int:
        return len(self._tasks)

    def status(self) -> List[Dict]:
        return [t.to_dict() for t in self._tasks.values()]
