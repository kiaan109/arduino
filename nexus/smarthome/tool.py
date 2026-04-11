"""
Smart Home Tool — Lets NEXUS control smart home devices via natural language.
Registered in the tool registry so agents can use it autonomously.
"""

from typing import Optional, Any

# Global hub reference (set during server startup)
_hub = None


def set_hub(hub):
    global _hub
    _hub = hub


async def smarthome_control_tool(
    command: str,
    device: Optional[str] = None,
    action: Optional[str] = None,
    value: Optional[Any] = None,
) -> str:
    """
    Control smart home devices.

    Args:
        command: Natural language command ("turn off living room lights")
        device: Specific device ID (optional)
        action: Specific action (turn_on, turn_off, set_temperature, etc.)
        value: Value for actions that need it (temperature, brightness %)

    Returns:
        Result string
    """
    if not _hub:
        return "Smart home hub not initialized."

    # Natural language mode
    if command and not (device and action):
        result = await _hub.natural_language_command(command)
    elif device and action:
        result = await _hub.execute(device, action, value)
    else:
        # List devices
        data = await _hub.get_all_devices()
        devices = data.get("devices", [])
        if not devices:
            return "No smart home devices found."
        lines = [f"Smart home devices ({len(devices)}):"]
        for d in devices[:20]:
            lines.append(f"  {d['name']} ({d['type']}) — {d['state']}")
        return "\n".join(lines)

    if result.get("success"):
        return f"Done: {result.get('device', '')} → {result.get('action', '')} (state: {result.get('new_state', '')})"
    else:
        return f"Failed: {result.get('error', 'Unknown error')}"


async def smarthome_query_tool(query: str = "all") -> str:
    """
    Query the state of smart home devices.

    Args:
        query: Device name, type, or 'all'

    Returns:
        Device status string
    """
    if not _hub:
        return "Smart home hub not initialized."

    data = await _hub.get_all_devices()
    devices = data.get("devices", [])

    if query.lower() == "all" or not query:
        if not devices:
            return "No devices connected."
        lines = ["Current smart home state:"]
        by_type = {}
        for d in devices:
            by_type.setdefault(d["type"], []).append(d)
        for dtype, devs in sorted(by_type.items()):
            lines.append(f"\n{dtype.title()}s:")
            for d in devs:
                lines.append(f"  {d['name']}: {d['state']}")
        return "\n".join(lines)

    # Filter by name/type
    matches = [
        d for d in devices
        if query.lower() in d["name"].lower() or query.lower() in d["type"].lower()
    ]
    if not matches:
        return f"No devices matching '{query}'"
    return "\n".join(f"{d['name']} ({d['type']}): {d['state']}" for d in matches)
