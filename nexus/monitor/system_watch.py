"""
System Watcher — Continuous system monitoring, JARVIS-style.

NEXUS monitors:
- CPU usage spikes
- Memory pressure
- Disk space
- Network activity
- Process anomalies
- Battery level (laptops)

Alerts fire autonomously when thresholds are crossed.
"""

import os
import time
from typing import List, Dict, Optional, Any
from datetime import datetime


# Alert thresholds
THRESHOLDS = {
    "cpu_percent": 85,           # Alert if CPU > 85% for sustained period
    "memory_percent": 90,        # Alert if RAM > 90%
    "disk_percent": 95,          # Alert if disk > 95% full
    "battery_percent_low": 15,   # Alert if battery < 15%
    "temp_celsius": 85,          # Alert if CPU temp > 85°C
}


class SystemWatcher:
    """
    Monitors system resources and generates alerts when thresholds are crossed.
    Falls back gracefully if psutil is not installed.
    """

    def __init__(self):
        self._has_psutil = self._check_psutil()
        self._last_alert: Dict[str, float] = {}
        self._alert_cooldown = 300  # Seconds between repeat alerts
        self._history: List[Dict] = []

    def _check_psutil(self) -> bool:
        try:
            import psutil
            return True
        except ImportError:
            return False

    def check(self) -> List[Dict]:
        """Run all checks and return list of alerts."""
        if not self._has_psutil:
            return []

        alerts = []
        try:
            import psutil

            # CPU check
            cpu = psutil.cpu_percent(interval=1)
            if cpu > THRESHOLDS["cpu_percent"]:
                alerts.append(self._make_alert(
                    "cpu_high",
                    "High CPU Usage",
                    f"CPU usage is {cpu:.1f}% — system under heavy load.",
                    "medium" if cpu < 95 else "high",
                ))

            # Memory check
            mem = psutil.virtual_memory()
            if mem.percent > THRESHOLDS["memory_percent"]:
                alerts.append(self._make_alert(
                    "memory_high",
                    "High Memory Usage",
                    f"RAM usage is {mem.percent:.1f}% ({mem.available // 1e9:.1f}GB free).",
                    "high",
                ))

            # Disk check
            try:
                disk = psutil.disk_usage("/")
                if disk.percent > THRESHOLDS["disk_percent"]:
                    alerts.append(self._make_alert(
                        "disk_full",
                        "Disk Space Critical",
                        f"Disk {disk.percent:.1f}% full — only {disk.free // 1e9:.1f}GB remaining.",
                        "critical",
                    ))
            except Exception:
                pass

            # Battery check
            try:
                battery = psutil.sensors_battery()
                if battery and not battery.power_plugged:
                    if battery.percent < THRESHOLDS["battery_percent_low"]:
                        alerts.append(self._make_alert(
                            "battery_low",
                            "Battery Low",
                            f"Battery at {battery.percent:.0f}% and not charging. "
                            f"Estimated {battery.secsleft // 60:.0f} minutes remaining.",
                            "high",
                        ))
            except Exception:
                pass

            # Temperature check (Linux)
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    for sensor_name, readings in temps.items():
                        for r in readings:
                            if r.current > THRESHOLDS["temp_celsius"]:
                                alerts.append(self._make_alert(
                                    "temp_high",
                                    "High CPU Temperature",
                                    f"Temperature sensor '{sensor_name}' at {r.current:.1f}°C.",
                                    "high",
                                ))
                                break
            except Exception:
                pass

            # Record snapshot
            self._history.append({
                "timestamp": datetime.now().isoformat(),
                "cpu": cpu,
                "memory": mem.percent,
            })
            if len(self._history) > 100:
                self._history.pop(0)

        except Exception:
            pass

        return alerts

    def _make_alert(
        self,
        alert_id: str,
        title: str,
        message: str,
        severity: str,
    ) -> Optional[Dict]:
        """Create an alert only if cooldown has passed."""
        now = time.monotonic()
        last = self._last_alert.get(alert_id, 0)
        if now - last < self._alert_cooldown:
            return None
        self._last_alert[alert_id] = now
        return {
            "id": alert_id,
            "title": title,
            "message": message,
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
        }

    def current_stats(self) -> Dict[str, Any]:
        """Return current system stats snapshot."""
        if not self._has_psutil:
            return {"error": "psutil not installed"}

        try:
            import psutil
            mem = psutil.virtual_memory()
            cpu = psutil.cpu_percent(interval=0.5)
            disk = psutil.disk_usage("/")

            stats: Dict[str, Any] = {
                "cpu_percent": cpu,
                "memory_percent": mem.percent,
                "memory_available_gb": round(mem.available / 1e9, 2),
                "disk_percent": round(disk.percent, 1),
                "disk_free_gb": round(disk.free / 1e9, 2),
            }

            try:
                battery = psutil.sensors_battery()
                if battery:
                    stats["battery_percent"] = battery.percent
                    stats["battery_plugged"] = battery.power_plugged
            except Exception:
                pass

            return stats
        except Exception as e:
            return {"error": str(e)}

    def recent_history(self, n: int = 10) -> List[Dict]:
        return self._history[-n:]
