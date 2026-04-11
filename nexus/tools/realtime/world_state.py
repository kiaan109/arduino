"""
World State Tracker — Keeps NEXUS aware of what is happening right now.

Continuously updates:
  - Current weather (OpenWeatherMap free tier)
  - Live news headlines (RSS)
  - Current time and date
  - Astronomical data (sunrise/sunset)
  - System time zone
  - Public IP / rough location

This is injected into NEXUS's context before every response so it
always knows what's happening in the real world.
"""

import asyncio
import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


# ── Weather ───────────────────────────────────────────────────────────────────

class WeatherFetcher:
    """
    Fetches current weather via OpenWeatherMap (free API, no credit card).
    Sign up at https://openweathermap.org/api — free tier allows 1000 calls/day.
    """

    def __init__(self):
        self.api_key = os.getenv("OPENWEATHER_API_KEY", "")
        self.city = os.getenv("NEXUS_CITY", "London")  # Change to your city
        self._cache: Optional[Dict] = None
        self._cache_time: float = 0
        self._ttl = 600  # 10 minutes

    async def fetch(self) -> Optional[Dict]:
        now = time.monotonic()
        if self._cache and (now - self._cache_time) < self._ttl:
            return self._cache

        if not self.api_key:
            # Fallback: open-meteo (no API key needed)
            return await self._fetch_open_meteo()

        try:
            url = (
                f"https://api.openweathermap.org/data/2.5/weather"
                f"?q={urllib.parse.quote(self.city)}&appid={self.api_key}&units=metric"
            )
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None,
                lambda: urllib.request.urlopen(url, timeout=8).read()
            )
            data = json.loads(raw)
            result = {
                "temp": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "condition": data["weather"][0]["description"].title(),
                "wind_speed": data["wind"]["speed"],
                "location": data["name"],
                "country": data["sys"]["country"],
            }
            self._cache = result
            self._cache_time = now
            return result
        except Exception:
            return await self._fetch_open_meteo()

    async def _fetch_open_meteo(self) -> Optional[Dict]:
        """Open-Meteo: completely free, no API key."""
        try:
            # First get coordinates for the city
            geo_url = (
                f"https://geocoding-api.open-meteo.com/v1/search"
                f"?name={urllib.parse.quote(self.city)}&count=1&language=en&format=json"
            )
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(geo_url, timeout=8).read()
            )
            geo = json.loads(raw)
            results = geo.get("results", [])
            if not results:
                return None

            r = results[0]
            lat, lon = r["latitude"], r["longitude"]

            # Fetch weather
            weather_url = (
                f"https://api.open-meteo.com/v1/forecast"
                f"?latitude={lat}&longitude={lon}"
                f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"
            )
            raw2 = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(weather_url, timeout=8).read()
            )
            w = json.loads(raw2)
            current = w.get("current", {})
            code = current.get("weather_code", 0)
            return {
                "temp": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "condition": _wmo_to_text(code),
                "wind_speed": current.get("wind_speed_10m"),
                "location": r.get("name", self.city),
                "country": r.get("country", ""),
            }
        except Exception:
            return None


def _wmo_to_text(code: int) -> str:
    """WMO weather code to description."""
    codes = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Foggy", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
        95: "Thunderstorm", 96: "Thunderstorm with hail",
    }
    return codes.get(code, f"Code {code}")


# ── News ──────────────────────────────────────────────────────────────────────

class NewsFetcher:
    """Fetches live news headlines from RSS feeds."""

    FEEDS = [
        ("BBC News", "http://feeds.bbci.co.uk/news/rss.xml"),
        ("Reuters", "https://feeds.reuters.com/reuters/topNews"),
        ("Tech", "https://feeds.arstechnica.com/arstechnica/index"),
        ("AI News", "https://rss.arxiv.org/rss/cs.AI"),
    ]

    def __init__(self):
        self._cache: List[Dict] = []
        self._cache_time: float = 0
        self._ttl = 300  # 5 minutes

    async def fetch(self) -> List[Dict]:
        now = time.monotonic()
        if self._cache and (now - self._cache_time) < self._ttl:
            return self._cache

        headlines = []
        for source, url in self.FEEDS:
            items = await self._fetch_feed(source, url)
            headlines.extend(items)

        self._cache = headlines[:20]
        self._cache_time = now
        return self._cache

    async def _fetch_feed(self, source: str, url: str) -> List[Dict]:
        try:
            import xml.etree.ElementTree as ET
            req = urllib.request.Request(
                url, headers={"User-Agent": "NEXUS-AI/2.0 News Reader"}
            )
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=8).read()
            )
            xml_text = raw.decode("utf-8", errors="replace")
            xml_text = xml_text.replace('xmlns="http://www.w3.org/2005/Atom"', '')
            root = ET.fromstring(xml_text)

            items = root.findall(".//item") or root.findall(".//entry")
            results = []
            for item in items[:3]:
                title = (item.findtext("title") or "").strip()
                if title:
                    results.append({"title": title, "source": source})
            return results
        except Exception:
            return []


# ── World State Tracker ───────────────────────────────────────────────────────

class WorldStateTracker:
    """
    Aggregates all real-time data sources into a single world-state snapshot.
    Updated continuously in the background.
    Injected into NEXUS context before each response.
    """

    def __init__(self):
        self.weather_fetcher = WeatherFetcher()
        self.news_fetcher = NewsFetcher()
        self._state: Dict[str, Any] = {}
        self._running = False

    async def start_background_updates(self):
        """Start continuous background updates."""
        self._running = True
        while self._running:
            await self._update()
            await asyncio.sleep(120)  # Update every 2 minutes

    async def _update(self):
        """Refresh all data sources."""
        now = datetime.now()
        weather = await self.weather_fetcher.fetch()
        news = await self.news_fetcher.fetch()

        self._state = {
            "timestamp": now.isoformat(),
            "datetime": {
                "date": now.strftime("%A, %B %d %Y"),
                "time": now.strftime("%H:%M:%S"),
                "day_of_week": now.strftime("%A"),
                "timezone": str(datetime.now(timezone.utc).astimezone().tzinfo),
                "unix": int(now.timestamp()),
            },
            "weather": weather or {},
            "news": news[:10],
        }

    def snapshot(self) -> Dict[str, Any]:
        """Return current world state."""
        return dict(self._state)

    def context_string(self) -> str:
        """
        Format the world state as a context string for injection into LLM prompts.
        This makes NEXUS aware of current date, time, weather, and news.
        """
        if not self._state:
            return ""

        dt = self._state.get("datetime", {})
        weather = self._state.get("weather", {})
        news = self._state.get("news", [])

        parts = [
            f"[REAL-TIME CONTEXT — {dt.get('date','')} {dt.get('time','')}]"
        ]

        if weather:
            loc = weather.get("location", "")
            temp = weather.get("temp")
            cond = weather.get("condition", "")
            if temp is not None:
                parts.append(f"Weather: {cond}, {temp:.1f}°C in {loc}")

        if news:
            headlines = " | ".join(n["title"] for n in news[:3])
            parts.append(f"Top news: {headlines}")

        return " | ".join(parts)

    def stop(self):
        self._running = False
