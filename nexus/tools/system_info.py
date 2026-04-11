"""
System Info Tool - Returns system resource information.
Helps NEXUS understand its running environment.
"""

import platform
import os


def system_info_tool(category: str = "all") -> str:
    """
    Get system information.

    Args:
        category: 'all', 'cpu', 'memory', 'disk', 'os', 'python'

    Returns:
        Formatted system info string
    """
    try:
        import psutil
        has_psutil = True
    except ImportError:
        has_psutil = False

    results = {}

    if category in ("all", "os"):
        results["OS"] = {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version()[:60],
            "machine": platform.machine(),
            "hostname": platform.node(),
        }

    if category in ("all", "python"):
        results["Python"] = {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
        }

    if category in ("all", "cpu") and has_psutil:
        cpu_freq = psutil.cpu_freq()
        results["CPU"] = {
            "cores_physical": psutil.cpu_count(logical=False),
            "cores_logical": psutil.cpu_count(logical=True),
            "usage_percent": psutil.cpu_percent(interval=0.5),
            "frequency_mhz": round(cpu_freq.current, 1) if cpu_freq else "N/A",
        }

    if category in ("all", "memory") and has_psutil:
        mem = psutil.virtual_memory()
        results["Memory"] = {
            "total_gb": round(mem.total / 1e9, 2),
            "available_gb": round(mem.available / 1e9, 2),
            "used_percent": mem.percent,
        }

    if category in ("all", "disk") and has_psutil:
        try:
            disk = psutil.disk_usage("/")
            results["Disk"] = {
                "total_gb": round(disk.total / 1e9, 2),
                "free_gb": round(disk.free / 1e9, 2),
                "used_percent": round(disk.percent, 1),
            }
        except Exception:
            pass

    if not results:
        return f"System: {platform.system()} {platform.release()}, Python {platform.python_version()}"

    # Format output
    lines = []
    for section, data in results.items():
        lines.append(f"\n{section}:")
        for key, val in data.items():
            lines.append(f"  {key}: {val}")

    return "\n".join(lines).strip()
