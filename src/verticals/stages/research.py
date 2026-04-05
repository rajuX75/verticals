"""
Stage 1: Research — DuckDuckGo search + optional source scraping.
Anti-hallucination gate: provides factual grounding for the script LLM.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field

import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

from ..config_schema import AppConfig, NicheProfile

logger = logging.getLogger("verticals.research")


@dataclass
class ResearchResult:
    """Container for all research data collected for a topic."""

    topic: str
    search_results: list[dict[str, str]] = field(default_factory=list)
    scraped_content: list[dict[str, str]] = field(default_factory=list)
    key_facts: list[str] = field(default_factory=list)

    def to_context(self) -> str:
        """Format all research as a single context string for the LLM."""
        parts = [f"# Research Data for: {self.topic}\n"]

        parts.append("## Search Results")
        for i, r in enumerate(self.search_results, 1):
            parts.append(f"\n### Source {i}: {r.get('title', 'N/A')}")
            parts.append(f"URL: {r.get('href', 'N/A')}")
            parts.append(f"Snippet: {r.get('body', 'N/A')}")

        if self.scraped_content:
            parts.append("\n## Scraped Source Content")
            for i, s in enumerate(self.scraped_content, 1):
                parts.append(f"\n### Full Source {i}: {s.get('url', 'N/A')}")
                parts.append(s.get("content", "N/A"))

        return "\n".join(parts)

    def source_urls(self) -> list[str]:
        """Return all source URLs for citation."""
        urls = [r.get("href", "") for r in self.search_results if r.get("href")]
        urls += [s.get("url", "") for s in self.scraped_content if s.get("url")]
        return list(dict.fromkeys(urls))  # Deduplicate preserving order


class ResearchStage:
    """Execute research pipeline: search → scrape → compile facts."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.research_cfg = config.research

    def run(self, topic: str) -> ResearchResult:
        """Run the full research pipeline synchronously."""
        logger.info("Starting research for topic: %s", topic)
        result = ResearchResult(topic=topic)

        # Step 1: DuckDuckGo search
        result.search_results = self._search(topic)
        logger.info("Found %d search results", len(result.search_results))

        # Step 2: Scrape source URLs if enabled
        if self.research_cfg.scrape_sources and result.search_results:
            urls = [
                r["href"]
                for r in result.search_results
                if r.get("href")
            ][: self.research_cfg.max_scrape_urls]

            result.scraped_content = asyncio.run(self._scrape_urls(urls))
            logger.info("Scraped %d sources", len(result.scraped_content))

        return result

    def _search(self, topic: str) -> list[dict[str, str]]:
        """Search DuckDuckGo for the topic."""
        try:
            with DDGS() as ddgs:
                results = list(
                    ddgs.text(
                        keywords=topic,
                        region=self.research_cfg.region,
                        safesearch=self.research_cfg.safe_search,
                        timelimit=self._map_recency(
                            self.research_cfg.search_recency.value
                        ),
                        max_results=self.research_cfg.max_results,
                    )
                )
            return results
        except Exception as e:
            logger.error("DuckDuckGo search failed: %s", e)
            return []

    async def _scrape_urls(self, urls: list[str]) -> list[dict[str, str]]:
        """Scrape multiple URLs concurrently."""
        async with httpx.AsyncClient(
            timeout=self.research_cfg.scrape_timeout,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; VerticalsBot/0.1)"},
        ) as client:
            tasks = [self._scrape_single(client, url) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        scraped = []
        for r in results:
            if isinstance(r, dict) and r.get("content"):
                scraped.append(r)
            elif isinstance(r, Exception):
                logger.warning("Scrape failed: %s", r)

        return scraped

    async def _scrape_single(
        self, client: httpx.AsyncClient, url: str
    ) -> dict[str, str]:
        """Scrape a single URL and extract clean text."""
        try:
            resp = await client.get(url)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            # Remove script, style, nav, footer, header tags
            for tag in soup(
                ["script", "style", "nav", "footer", "header", "aside", "form"]
            ):
                tag.decompose()

            # Extract text
            text = soup.get_text(separator="\n", strip=True)

            # Clean up excessive whitespace
            text = re.sub(r"\n{3,}", "\n\n", text)
            text = text[: self.research_cfg.max_content_length]

            return {"url": url, "content": text}
        except Exception as e:
            logger.debug("Failed to scrape %s: %s", url, e)
            return {"url": url, "content": ""}

    @staticmethod
    def _map_recency(recency: str) -> str | None:
        """Map config recency to DuckDuckGo timelimit."""
        mapping = {
            "day": "d",
            "week": "w",
            "month": "m",
            "year": "y",
            "all": None,
        }
        return mapping.get(recency)
