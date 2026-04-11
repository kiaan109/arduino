"""
Smart Home Hub — NEXUS integration for home automation.

Connects to:
  1. Home Assistant (recommended — supports Google Nest, Alexa, Zigbee, Z-Wave,
                     Ring, Philips Hue, SmartThings, and 3000+ other devices)
  2. Google Home / Nest API (direct)
  3. Amazon Alexa API (direct via Skills or local)
  4. Any local device via MQTT

Home Assistant is the recommended approach because it acts as a single
unified API for ALL your smart home devices regardless of brand.
Install it free at https://www.home-assistant.io/
"""

import os
import json
import asyncio
import urllib.request
import urllib.parse
from typing import Dict, Any, List, Optional
from datetime import datetime


# ── Device model ─────────────────────────────────────────────────────────────

class Device:
    def __init__(
        self,
        id: str,
        name: str,
        device_type: str,
        state: str,
        attributes: Optional[Dict] = None,
        source: str = "unknown",
    ):
        self.id = id
        self.name = name
        self.type = device_type  # light, switch, thermostat, camera, lock, etc.
        self.state = state  # on, off, locked, unlocked, 21.5 (temp), etc.
        self.attributes = attributes or {}
        self.source = source  # homeassistant, google, alexa, mqtt

    def to_dict(self) -> Dict:
        return {
            "id": self.id, "name": self.name, "type": self.type,
            "state": self.state, "attributes": self.attributes, "source": self.source,
        }


# ── Home Assistant integration ────────────────────────────────────────────────

class HomeAssistantClient:
    """
    Full Home Assistant REST API client.
    This is the most powerful integration — HA supports EVERYTHING.

    Setup:
      1. Install Home Assistant: https://www.home-assistant.io/installation/
      2. Create a Long-Lived Access Token in HA:
         Profile → Security → Long-Lived Access Tokens → Create
      3. Set environment variables:
         HASS_URL=http://homeassistant.local:8123
         HASS_TOKEN=your_token_here
    """

    def __init__(self):
        self.base_url = os.getenv("HASS_URL", "http://homeassistant.local:8123")
        self.token = os.getenv("HASS_TOKEN", "")
        self.available = False

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    async def check_connection(self) -> bool:
        if not self.token:
            return False
        try:
            loop = asyncio.get_event_loop()
            req = urllib.request.Request(
                f"{self.base_url}/api/",
                headers=self._headers(),
            )
            raw = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=5).read()
            )
            data = json.loads(raw)
            self.available = "message" in data
            return self.available
        except Exception:
            self.available = False
            return False

    async def get_states(self) -> List[Dict]:
        """Get all entity states from Home Assistant."""
        if not self.available:
            return []
        try:
            loop = asyncio.get_event_loop()
            req = urllib.request.Request(
                f"{self.base_url}/api/states",
                headers=self._headers(),
            )
            raw = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=10).read()
            )
            return json.loads(raw)
        except Exception:
            return []

    async def call_service(
        self, domain: str, service: str, entity_id: str, **kwargs
    ) -> bool:
        """Call a Home Assistant service (turn on, turn off, etc.)."""
        if not self.available:
            return False
        try:
            data = json.dumps({"entity_id": entity_id, **kwargs}).encode()
            req = urllib.request.Request(
                f"{self.base_url}/api/services/{domain}/{service}",
                data=data,
                headers={**self._headers(), "Content-Type": "application/json"},
                method="POST",
            )
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=8).read()
            )
            return True
        except Exception:
            return False

    def parse_entities(self, states: List[Dict]) -> List[Device]:
        """Convert HA entities to Device objects."""
        devices = []
        interesting_domains = {
            "light", "switch", "climate", "lock", "cover",
            "media_player", "camera", "sensor", "binary_sensor",
            "fan", "vacuum", "alarm_control_panel",
        }
        for s in states:
            entity_id = s.get("entity_id", "")
            domain = entity_id.split(".")[0]
            if domain not in interesting_domains:
                continue
            attr = s.get("attributes", {})
            devices.append(Device(
                id=entity_id,
                name=attr.get("friendly_name", entity_id),
                device_type=domain,
                state=s.get("state", "unknown"),
                attributes={
                    k: v for k, v in attr.items()
                    if k in ("brightness", "temperature", "current_temperature",
                             "color_temp", "rgb_color", "volume_level", "media_title")
                },
                source="homeassistant",
            ))
        return devices


# ── Google Home / Nest ────────────────────────────────────────────────────────

class GoogleHomeClient:
    """
    Google Nest / Google Home integration.

    Best approach: Use Home Assistant with the Google integration.
    Direct API requires OAuth2 setup at:
    https://console.cloud.google.com/apis/library/smartdevicemanagement.googleapis.com

    Environment variables:
      GOOGLE_PROJECT_ID=your-project-id
      GOOGLE_ACCESS_TOKEN=your_oauth_token  (short-lived, use HA instead)
    """

    def __init__(self):
        self.project_id = os.getenv("GOOGLE_PROJECT_ID", "")
        self.access_token = os.getenv("GOOGLE_ACCESS_TOKEN", "")
        self.available = bool(self.project_id and self.access_token)

    async def get_devices(self) -> List[Device]:
        if not self.available:
            return []
        try:
            url = (
                f"https://smartdevicemanagement.googleapis.com/v1"
                f"/enterprises/{self.project_id}/devices"
            )
            req = urllib.request.Request(
                url,
                headers={"Authorization": f"Bearer {self.access_token}"},
            )
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=10).read()
            )
            data = json.loads(raw)
            devices = []
            for d in data.get("devices", []):
                name = d.get("parentRelations", [{}])[0].get("displayName", d["name"])
                dtype = d.get("type", "").split(".")[-1].lower()
                traits = d.get("traits", {})
                state = "on"
                if "sdm.devices.traits.Connectivity" in traits:
                    state = traits["sdm.devices.traits.Connectivity"].get("status", "on").lower()
                devices.append(Device(
                    id=d["name"], name=name, device_type=dtype,
                    state=state, source="google",
                ))
            return devices
        except Exception:
            return []


# ── Amazon Alexa ──────────────────────────────────────────────────────────────

class AlexaClient:
    """
    Amazon Alexa / Echo / Smart Home integration.

    Best approach: Home Assistant + Alexa Media Player integration.
    Direct API requires Amazon developer account + Alexa Smart Home Skill.

    Environment variables:
      ALEXA_CLIENT_ID=your_client_id
      ALEXA_CLIENT_SECRET=your_secret
      ALEXA_REFRESH_TOKEN=your_refresh_token

    Easier: Install 'Alexa Media Player' in Home Assistant and use HASS client.
    """

    def __init__(self):
        self.available = bool(os.getenv("ALEXA_CLIENT_ID"))
        # Full OAuth2 implementation would go here

    async def get_devices(self) -> List[Device]:
        # Stub — real implementation requires OAuth2 + Alexa API
        return []

    async def send_command(self, device: str, command: str) -> bool:
        return False


# ── MQTT (Local IoT) ──────────────────────────────────────────────────────────

class MQTTClient:
    """
    MQTT broker integration for local IoT devices (ESP32, Arduino, etc.).
    This lets NEXUS talk directly to custom hardware.

    Environment variables:
      MQTT_BROKER=192.168.1.xxx
      MQTT_PORT=1883
      MQTT_USER=username
      MQTT_PASSWORD=password
    """

    def __init__(self):
        self.broker = os.getenv("MQTT_BROKER", "")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self._client = None
        self.available = False
        self._subscriptions: Dict[str, str] = {}  # topic -> latest value

    async def connect(self) -> bool:
        if not self.broker:
            return False
        try:
            import paho.mqtt.client as mqtt  # type: ignore
            self._client = mqtt.Client(client_id="nexus-ai")
            user = os.getenv("MQTT_USER")
            passwd = os.getenv("MQTT_PASSWORD")
            if user:
                self._client.username_pw_set(user, passwd)
            self._client.on_message = self._on_message
            self._client.connect(self.broker, self.port, 60)
            self._client.loop_start()
            self.available = True
            # Subscribe to all device status topics
            self._client.subscribe("nexus/#")
            return True
        except Exception:
            return False

    def _on_message(self, client, userdata, msg):
        self._subscriptions[msg.topic] = msg.payload.decode("utf-8", errors="replace")

    async def publish(self, topic: str, payload: str) -> bool:
        if not self._client or not self.available:
            return False
        try:
            self._client.publish(topic, payload)
            return True
        except Exception:
            return False

    async def get_devices(self) -> List[Device]:
        devices = []
        for topic, value in self._subscriptions.items():
            name = topic.replace("nexus/", "").replace("/state", "").replace("_", " ").title()
            devices.append(Device(
                id=topic, name=name, device_type="mqtt",
                state=value, source="mqtt",
            ))
        return devices


# ── Smart Home Hub (aggregator) ───────────────────────────────────────────────

class SmartHomeHub:
    """
    Unified smart home controller.
    Aggregates all device sources and provides a single API to NEXUS.
    """

    def __init__(self):
        self.hass = HomeAssistantClient()
        self.google = GoogleHomeClient()
        self.alexa = AlexaClient()
        self.mqtt = MQTTClient()
        self._devices: Dict[str, Device] = {}
        self._connected = False

    async def initialize(self):
        """Connect to all available sources."""
        results = await asyncio.gather(
            self.hass.check_connection(),
            self.mqtt.connect(),
            return_exceptions=True,
        )
        self._connected = any(r is True for r in results)
        await self.refresh_devices()

    async def refresh_devices(self):
        """Refresh device list from all sources."""
        all_devices = []

        # Home Assistant (most devices come from here)
        if self.hass.available:
            states = await self.hass.get_states()
            all_devices.extend(self.hass.parse_entities(states))

        # Google Home
        google_devices = await self.google.get_devices()
        all_devices.extend(google_devices)

        # MQTT local devices
        mqtt_devices = await self.mqtt.get_devices()
        all_devices.extend(mqtt_devices)

        self._devices = {d.id: d for d in all_devices}

    async def get_all_devices(self) -> Dict:
        await self.refresh_devices()
        return {
            "devices": [d.to_dict() for d in self._devices.values()],
            "connected": self._connected,
            "sources": {
                "homeassistant": self.hass.available,
                "google": self.google.available,
                "alexa": self.alexa.available,
                "mqtt": self.mqtt.available,
            },
        }

    async def execute(
        self, device_id: str, action: str, value: Any = None
    ) -> Dict:
        """Execute a command on a device."""
        device = self._devices.get(device_id)
        if not device:
            return {"success": False, "error": f"Device '{device_id}' not found"}

        if device.source == "homeassistant":
            return await self._execute_hass(device, action, value)
        elif device.source == "mqtt":
            topic = device_id.replace("/state", "/set")
            payload = str(value) if value else ("ON" if action == "turn_on" else "OFF")
            success = await self.mqtt.publish(topic, payload)
            return {"success": success, "device": device.name, "action": action}
        else:
            return {"success": False, "error": "Direct control not supported for this device type. Use Home Assistant."}

    async def _execute_hass(self, device: Device, action: str, value: Any) -> Dict:
        """Execute through Home Assistant."""
        domain = device.type
        service_map = {
            "turn_on": ("homeassistant", "turn_on"),
            "turn_off": ("homeassistant", "turn_off"),
            "toggle": ("homeassistant", "toggle"),
            "set_temperature": ("climate", "set_temperature"),
            "set_brightness": ("light", "turn_on"),
            "lock": ("lock", "lock"),
            "unlock": ("lock", "unlock"),
            "open": ("cover", "open_cover"),
            "close": ("cover", "close_cover"),
        }

        svc = service_map.get(action, ("homeassistant", action))
        kwargs = {}
        if action == "set_temperature" and value:
            kwargs["temperature"] = float(value)
        elif action == "set_brightness" and value:
            kwargs["brightness"] = int(float(value) * 255 / 100)

        ok = await self.hass.call_service(svc[0], svc[1], device.id, **kwargs)
        if ok:
            device.state = "on" if "on" in action else ("off" if "off" in action else device.state)
        return {
            "success": ok,
            "device": device.name,
            "action": action,
            "new_state": device.state,
        }

    async def natural_language_command(self, command: str) -> Dict:
        """
        Parse a natural language command and execute it.
        E.g. "Turn off the living room lights"
            "Set thermostat to 22 degrees"
            "Lock the front door"
        """
        cmd_lower = command.lower()

        # Find matching device by name
        target = None
        for device in self._devices.values():
            if any(word in cmd_lower for word in device.name.lower().split()):
                target = device
                break

        if not target:
            return {"success": False, "error": "No matching device found"}

        # Determine action
        if "turn on" in cmd_lower or "switch on" in cmd_lower:
            action = "turn_on"
        elif "turn off" in cmd_lower or "switch off" in cmd_lower:
            action = "turn_off"
        elif "lock" in cmd_lower:
            action = "lock"
        elif "unlock" in cmd_lower:
            action = "unlock"
        elif "open" in cmd_lower:
            action = "open"
        elif "close" in cmd_lower:
            action = "close"
        else:
            action = "toggle"

        return await self.execute(target.id, action)

    def status(self) -> Dict:
        return {
            "connected": self._connected,
            "device_count": len(self._devices),
            "devices": [d.to_dict() for d in list(self._devices.values())[:5]],
        }
