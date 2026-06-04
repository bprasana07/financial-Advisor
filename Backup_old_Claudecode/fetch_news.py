"""
fetch_news.py
─────────────
Coded tool for the News Agent.
Uses NewsAPI.org (free tier: 100 req/day).

Required: NEWSAPI_KEY in .env
"""

import _ssl_fix  # noqa — must be before any HTTPS calls
import os, requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
from neuro_san.interfaces.coded_tool import CodedTool

NEWSAPI_URL = "https://newsapi.org/v2/everything"


class FetchNews(CodedTool):
    """
    Retrieve latest financial news for companies / tickers.

    Args:
        query     (str)  — search query, e.g. "Apple AAPL earnings"
        tickers   (str)  — comma-separated symbols (used to build query)
        max_items (int)  — max articles to return (default 10)
    """

    def invoke(self, args: dict, sly_data: dict) -> tuple:
        query     = args.get("query", "").strip()
        raw_tck   = args.get("tickers", "")
        max_items = int(args.get("max_items", 10))

        tickers = [t.strip().upper() for t in raw_tck.replace(",", " ").split() if t.strip()]

        # Build query from tickers if no explicit query
        if not query and tickers:
            query = " OR ".join(tickers)
        if not query:
            return ("No query or tickers provided for news search.", sly_data)

        api_key = os.getenv("NEWSAPI_KEY", "")
        if not api_key:
            return ("NEWSAPI_KEY not set in .env. Sign up free at https://newsapi.org", sly_data)

        params = {
            "q":        query,
            "apiKey":   api_key,
            "language": "en",
            "sortBy":   "publishedAt",
            "pageSize": min(max_items, 20),
            "from":     (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
        }

        try:
            r = requests.get(NEWSAPI_URL, params=params, timeout=12)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            return (f"ERROR calling NewsAPI: {e}", sly_data)

        articles = data.get("articles", [])
        if not articles:
            return (f"No news articles found for query: '{query}'", sly_data)

        lines = [f"LATEST NEWS — \"{query}\"  ({len(articles)} articles, past 7 days)"]
        for i, art in enumerate(articles[:max_items], 1):
            pub    = (art.get("publishedAt") or "")[:10]
            title  = art.get("title") or "No title"
            source = (art.get("source") or {}).get("name", "Unknown")
            desc   = (art.get("description") or "")[:200]
            url    = art.get("url", "")
            lines.append(
                f"\n  {i}. [{pub}] {title}\n"
                f"     Source: {source}\n"
                + (f"     {desc}...\n" if desc else "")
                + (f"     {url}" if url else "")
            )

        return ("\n".join(lines), sly_data)
