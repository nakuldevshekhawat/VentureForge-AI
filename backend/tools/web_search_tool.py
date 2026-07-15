"""
VentureForge AI — Web Search Tool
Mock implementation for prototype (returns curated snippets based on keywords).
Can be swapped for a real API by setting SEARCH_API_KEY in environment.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SearchSnippet:
    title: str
    snippet: str
    url: str


@dataclass
class SearchResult:
    query: str
    snippets: list[SearchSnippet]

    @property
    def formatted(self) -> str:
        parts = [f"Search results for: {self.query}\n"]
        for i, s in enumerate(self.snippets, 1):
            parts.append(f"[{i}] {s.title}\n{s.snippet}")
        return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Mock knowledge snippets by keyword category
# ---------------------------------------------------------------------------

_MOCK_DATA: list[dict] = [
    {
        "keywords": ["india saas", "india software", "india tech market"],
        "title": "India SaaS Market Report 2024",
        "snippet": "India's SaaS market is projected to reach $50 billion by 2030, growing at a CAGR of 20-21%. Currently valued at approximately $13 billion, India is emerging as the second largest SaaS hub globally.",
        "url": "https://nasscom.in/saas-report-2024",
    },
    {
        "keywords": ["upi payments", "india fintech", "india payments"],
        "title": "India Fintech Growth 2024 — RBI Data",
        "snippet": "UPI recorded 13.4 billion transactions in March 2024 worth ₹19.78 trillion. India's fintech market is expected to reach $150 billion by 2025.",
        "url": "https://rbi.org.in/payments-data-2024",
    },
    {
        "keywords": ["edtech india", "online education india", "e-learning india"],
        "title": "India EdTech Market Analysis 2024",
        "snippet": "India's EdTech market is valued at $6 billion in 2023 and projected to reach $30 billion by 2030. K-12 segment and professional upskilling are the primary growth drivers.",
        "url": "https://statista.com/edtech-india-2024",
    },
    {
        "keywords": ["generative ai", "llm market", "ai startup"],
        "title": "Generative AI Market Outlook 2024",
        "snippet": "The global generative AI market is valued at $66.6 billion in 2024 and expected to reach $1.3 trillion by 2032, growing at a CAGR of 46%. Enterprise adoption is accelerating across all verticals.",
        "url": "https://grandviewresearch.com/genai-2024",
    },
    {
        "keywords": ["healthtech india", "telemedicine india", "digital health"],
        "title": "India Digital Health Market 2024",
        "snippet": "India's digital health market is expected to reach $10 billion by 2025. Telemedicine adoption grew 400% post-COVID and continues at 20% CAGR. Tier-2/3 cities represent the highest growth opportunity.",
        "url": "https://nhp.gov.in/digital-health-2024",
    },
    {
        "keywords": ["startup funding india", "venture capital india", "seed funding"],
        "title": "India Startup Funding Report H1 2024",
        "snippet": "Indian startups raised $4.1 billion in H1 2024 across 400+ deals. Fintech, SaaS, and consumer tech dominated. Median seed round size: $1.2M. Pre-Series A valuations averaging $8-15M.",
        "url": "https://tracxn.com/india-funding-2024",
    },
]


async def web_search(query: str, num_results: int = 3) -> SearchResult:
    """
    Search for recent web data relevant to the query.

    In prototype mode: returns curated mock snippets based on keyword matching.
    In production mode (SEARCH_API_KEY set): calls real search API.
    """
    from backend.config import get_settings

    settings = get_settings()

    # Check if real search API is configured
    search_api_key = getattr(settings, "search_api_key", None)
    if search_api_key:
        return await _real_search(query, num_results, search_api_key)

    return _mock_search(query, num_results)


def _mock_search(query: str, num_results: int) -> SearchResult:
    """Return mock snippets based on keyword matching."""
    query_lower = query.lower()
    matched: list[SearchSnippet] = []

    for item in _MOCK_DATA:
        if any(kw in query_lower for kw in item["keywords"]):
            matched.append(
                SearchSnippet(
                    title=item["title"],
                    snippet=item["snippet"],
                    url=item["url"],
                )
            )
            if len(matched) >= num_results:
                break

    # If no keyword match, return the most relevant generic snippet
    if not matched:
        matched.append(
            SearchSnippet(
                title="India Startup Ecosystem Overview 2024",
                snippet="India has over 100,000 recognized startups with 108 unicorns. The ecosystem is driven by SaaS, fintech, edtech, and healthtech. Government initiatives like Startup India provide significant support.",
                url="https://dpiit.gov.in/startup-india-2024",
            )
        )

    return SearchResult(query=query, snippets=matched[:num_results])


async def _real_search(query: str, num_results: int, api_key: str) -> SearchResult:
    """Real search implementation stub — wire to SerpAPI or DuckDuckGo."""
    import httpx

    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://serpapi.com/search",
            params={"q": query, "num": num_results, "api_key": api_key},
            timeout=10.0,
        )
        data = response.json()

    snippets = [
        SearchSnippet(
            title=r.get("title", ""),
            snippet=r.get("snippet", ""),
            url=r.get("link", ""),
        )
        for r in data.get("organic_results", [])[:num_results]
    ]
    return SearchResult(query=query, snippets=snippets)
