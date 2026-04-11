"""
Feed Reader — Reads RSS/Atom feeds and web content autonomously.
NEXUS uses this to stay current with the world without user prompting.
"""

import json
import asyncio
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from datetime import datetime


# Default RSS feeds NEXUS monitors autonomously
DEFAULT_FEEDS = [
    # Technology & AI
    {"url": "https://feeds.feedburner.com/oreilly/radar/atom", "topic": "technology"},
    {"url": "https://rss.arxiv.org/rss/cs.AI", "topic": "AI research"},
    {"url": "https://feeds.arstechnica.com/arstechnica/technology-lab", "topic": "tech news"},
    # Science
    {"url": "https://rss.sciencedaily.com/rss/computers_math/artificial_intelligence.xml", "topic": "AI science"},
    # Security (for authorized security awareness)
    {"url": "https://feeds.feedburner.com/TheHackersNews", "topic": "security news"},
    # General knowledge
    {"url": "https://www.reddit.com/r/MachineLearning/.rss", "topic": "ML community"},
    {"url": "https://www.reddit.com/r/technology/.rss", "topic": "tech community"},
]


class FeedReader:
    """
    Autonomous RSS feed reader.
    Fetches, parses, and returns article content for learning.
    """

    def __init__(self, feeds: Optional[List[Dict]] = None):
        self.feeds = feeds or DEFAULT_FEEDS
        self._seen_urls: set = set()

    async def fetch_latest(self, max_articles: int = 5) -> List[Dict]:
        """Fetch latest articles from all configured feeds."""
        all_articles = []

        # Fetch feeds concurrently
        tasks = [
            asyncio.create_task(self._fetch_feed(feed))
            for feed in self.feeds
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, list):
                all_articles.extend(result)

        # Filter already-seen articles
        new_articles = [
            a for a in all_articles
            if a.get("url") not in self._seen_urls
        ]

        # Mark as seen
        for a in new_articles:
            if a.get("url"):
                self._seen_urls.add(a["url"])

        # Limit to most_recent
        return new_articles[:max_articles]

    async def fetch_url_content(self, url: str) -> str:
        """Fetch and extract text content from a URL."""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "NEXUS-AI/1.0 (Educational Research Bot)",
                    "Accept": "text/html,application/xhtml+xml",
                },
            )
            loop = asyncio.get_event_loop()
            response_bytes = await loop.run_in_executor(
                None, lambda: urllib.request.urlopen(req, timeout=8).read()
            )
            html = response_bytes.decode("utf-8", errors="replace")
            return self._extract_text(html)
        except Exception as e:
            return f"[Fetch error: {e}]"

    async def _fetch_feed(self, feed: Dict) -> List[Dict]:
        """Fetch and parse a single RSS feed."""
        try:
            loop = asyncio.get_event_loop()
            req = urllib.request.Request(
                feed["url"],
                headers={"User-Agent": "NEXUS-AI/1.0 RSS Reader"},
            )
            raw = await loop.run_in_executor(
                None,
                lambda: urllib.request.urlopen(req, timeout=10).read()
            )
            return self._parse_rss(raw.decode("utf-8", errors="replace"), feed)
        except Exception:
            return []

    def _parse_rss(self, xml_text: str, feed_info: Dict) -> List[Dict]:
        """Parse RSS/Atom XML into article dicts."""
        articles = []
        try:
            # Remove default namespace to simplify parsing
            xml_text = xml_text.replace('xmlns="http://www.w3.org/2005/Atom"', '')
            root = ET.fromstring(xml_text)

            # Handle RSS 2.0
            items = root.findall(".//item")
            # Handle Atom
            if not items:
                items = root.findall(".//entry")

            for item in items[:5]:
                title = (
                    item.findtext("title") or
                    item.findtext("title") or ""
                ).strip()

                url = (
                    item.findtext("link") or
                    (item.find("link").get("href") if item.find("link") is not None else "") or
                    ""
                )

                description = (
                    item.findtext("description") or
                    item.findtext("summary") or
                    item.findtext("content") or ""
                )

                # Strip HTML from description
                content = self._strip_html(description)[:500]

                if title and (url or content):
                    articles.append({
                        "title": title,
                        "url": url,
                        "content": content,
                        "topic": feed_info.get("topic", "general"),
                        "source": feed_info.get("url", ""),
                        "fetched_at": datetime.now().isoformat(),
                    })
        except Exception:
            pass
        return articles

    def _strip_html(self, text: str) -> str:
        """Remove HTML tags."""
        import re
        import html
        text = html.unescape(text or "")
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _extract_text(self, html: str) -> str:
        """Very simple text extraction from HTML."""
        import re
        import html as html_module
        # Remove scripts and styles
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
        # Remove tags
        text = re.sub(r'<[^>]+>', ' ', html)
        text = html_module.unescape(text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()[:2000]
