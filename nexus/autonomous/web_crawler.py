"""
Web Crawler — Lightweight autonomous web research.
NEXUS uses this to follow up on topics it's curious about.
"""

import asyncio
import urllib.request
import urllib.parse
import re
import html
from typing import Optional, List, Dict


class WebCrawler:
    """
    Simple async web crawler for autonomous research.
    Fetches pages, extracts text, and returns summaries.
    """

    def __init__(self):
        self._visited: set = set()
        self._headers = {
            "User-Agent": "NEXUS-AI/1.0 (Educational Research; Not for commercial use)",
            "Accept": "text/html,application/xhtml+xml,text/plain",
            "Accept-Language": "en-US,en;q=0.9",
        }

    async def fetch(self, url: str, max_chars: int = 3000) -> Optional[str]:
        """Fetch and extract text from a URL."""
        if url in self._visited:
            return None

        self._visited.add(url)

        try:
            req = urllib.request.Request(url, headers=self._headers)
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None,
                lambda: urllib.request.urlopen(req, timeout=10).read()
            )
            text = raw.decode("utf-8", errors="replace")
            clean = self._clean_html(text)
            return clean[:max_chars]
        except Exception as e:
            return None

    async def search_and_fetch(
        self, query: str, max_results: int = 3
    ) -> List[Dict[str, str]]:
        """Search DuckDuckGo and fetch top results."""
        # First get search results
        from nexus.tools.web_search import web_search_tool
        search_result = web_search_tool(query, max_results=max_results)

        return [{"query": query, "result": search_result, "source": "duckduckgo"}]

    async def fetch_wikipedia(self, topic: str) -> Optional[str]:
        """Fetch a Wikipedia article summary via the API."""
        try:
            encoded = urllib.parse.quote(topic.replace(" ", "_"))
            api_url = (
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
            )
            req = urllib.request.Request(
                api_url,
                headers={"User-Agent": "NEXUS-AI/1.0"},
            )
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(
                None,
                lambda: urllib.request.urlopen(req, timeout=10).read()
            )
            import json
            data = json.loads(raw.decode("utf-8"))
            extract = data.get("extract", "")
            title = data.get("title", topic)
            return f"Wikipedia: {title}\n\n{extract[:1500]}" if extract else None
        except Exception:
            return None

    def _clean_html(self, text: str) -> str:
        """Extract readable text from HTML."""
        text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
        text = re.sub(r'<nav[^>]*>.*?</nav>', '', text, flags=re.DOTALL)
        text = re.sub(r'<footer[^>]*>.*?</footer>', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = html.unescape(text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
