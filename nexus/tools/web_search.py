"""
Web Search Tool - DuckDuckGo search integration (no API key required).
Returns structured search results for the AI to reason over.
"""

import json
import urllib.parse
import urllib.request
import html
import re
from typing import List, Dict, Optional


def _clean_text(text: str) -> str:
    """Strip HTML tags and clean up whitespace."""
    text = html.unescape(text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def web_search_tool(query: str, max_results: int = 5) -> str:
    """
    Search the web using DuckDuckGo Instant Answer API.

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        Formatted search results string
    """
    if not query or not isinstance(query, str):
        return "Error: No search query provided"

    query = query.strip()[:200]  # Limit query length

    try:
        # DuckDuckGo Instant Answer API (no key required)
        encoded_q = urllib.parse.quote(query)
        url = f"https://api.duckduckgo.com/?q={encoded_q}&format=json&no_html=1&skip_disambig=1"

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "NEXUS-AI/1.0 (Educational AI Assistant)",
                "Accept": "application/json",
            },
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))

        results = []

        # Instant answer
        if data.get("AbstractText"):
            results.append(
                f"**Summary:** {_clean_text(data['AbstractText'])}\n"
                f"Source: {data.get('AbstractSource', 'Unknown')}"
            )

        # Related topics
        topics = data.get("RelatedTopics", [])
        for topic in topics[:max_results]:
            if isinstance(topic, dict) and topic.get("Text"):
                text = _clean_text(topic["Text"])
                if text:
                    results.append(f"- {text}")

        # Answer (if direct)
        if data.get("Answer"):
            results.insert(0, f"**Direct Answer:** {data['Answer']}")

        if not results:
            return f"No results found for: '{query}'"

        header = f"Search results for: '{query}'\n{'=' * 40}\n"
        return header + "\n".join(results[:max_results + 1])

    except urllib.error.URLError as e:
        return f"Search failed (network error): {e}"
    except Exception as e:
        return f"Search failed: {e}"
