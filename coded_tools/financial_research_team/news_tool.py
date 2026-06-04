"""Company News coded tool for the Financial Research Team agent network.

Primary source is yfinance (free, no key). If ALPHAVANTAGE_API_KEY is set in
the environment, it is used for richer headlines with sentiment scores.
"""

import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

import requests
import yfinance as yf

from neuro_san.interfaces.coded_tool import CodedTool

logger = logging.getLogger(__name__)


class CompanyNews(CodedTool):
    """Return recent company news headlines for a ticker."""

    def _from_yfinance(self, ticker_symbol: str, limit: int) -> List[Dict[str, Any]]:
        items = yf.Ticker(ticker_symbol).news or []
        out: List[Dict[str, Any]] = []
        for item in items[:limit]:
            # yfinance changed its shape: newer versions nest under "content".
            content = item.get("content", item)
            title = content.get("title")
            publisher = (
                content.get("provider", {}).get("displayName")
                if isinstance(content.get("provider"), dict)
                else content.get("publisher")
            )
            link = None
            if isinstance(content.get("canonicalUrl"), dict):
                link = content["canonicalUrl"].get("url")
            link = link or content.get("link")

            published = content.get("pubDate")
            if not published and item.get("providerPublishTime"):
                published = datetime.fromtimestamp(
                    item["providerPublishTime"], tz=timezone.utc
                ).isoformat()

            if title:
                out.append(
                    {
                        "title": title,
                        "publisher": publisher,
                        "published": published,
                        "link": link,
                    }
                )
        return out

    def _from_alpha_vantage(
        self, ticker_symbol: str, limit: int, api_key: str
    ) -> List[Dict[str, Any]]:
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "NEWS_SENTIMENT",
            "tickers": ticker_symbol,
            "limit": limit,
            "apikey": api_key,
        }
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        feed = resp.json().get("feed", [])
        out: List[Dict[str, Any]] = []
        for item in feed[:limit]:
            sentiment = None
            for ts in item.get("ticker_sentiment", []):
                if ts.get("ticker") == ticker_symbol:
                    sentiment = ts.get("ticker_sentiment_label")
            out.append(
                {
                    "title": item.get("title"),
                    "publisher": item.get("source"),
                    "published": item.get("time_published"),
                    "link": item.get("url"),
                    "summary": item.get("summary"),
                    "sentiment": sentiment,
                }
            )
        return out

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        ticker_symbol = str(args.get("ticker", "")).strip().upper()
        limit = int(args.get("limit", 5))
        if not ticker_symbol:
            return {"error": "No ticker provided. Pass a 'ticker' argument, e.g. AAPL."}

        api_key = os.getenv("ALPHAVANTAGE_API_KEY")
        try:
            if api_key:
                headlines = self._from_alpha_vantage(ticker_symbol, limit, api_key)
                source = "Alpha Vantage"
            else:
                headlines = self._from_yfinance(ticker_symbol, limit)
                source = "Yahoo Finance"

            if not headlines:
                # Fall back to yfinance if Alpha Vantage returned nothing.
                headlines = self._from_yfinance(ticker_symbol, limit)
                source = "Yahoo Finance"

            return {"ticker": ticker_symbol, "source": source, "headlines": headlines}

        except Exception as exc:  # noqa: BLE001
            logger.exception("News lookup failed for %s", ticker_symbol)
            return {"error": f"Could not fetch news for {ticker_symbol}: {exc}"}

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return await asyncio.to_thread(self.invoke, args, sly_data)
