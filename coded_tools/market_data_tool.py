"""Market Data coded tool for the Financial Research Team agent network.

Fetches live stock prices, key valuation metrics and a compact view of the
company's financial statements using yfinance (no API key required).
"""

import asyncio
import logging
from typing import Any, Dict

import yfinance as yf

from neuro_san.interfaces.coded_tool import CodedTool

logger = logging.getLogger(__name__)


def _num(value: Any) -> Any:
    """Coerce numpy / pandas scalars to plain JSON-safe Python numbers."""
    try:
        if value is None:
            return None
        return round(float(value), 4)
    except (TypeError, ValueError):
        return value


class MarketData(CodedTool):
    """Return prices, key metrics and statement snapshots for a ticker."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        ticker_symbol = str(args.get("ticker", "")).strip().upper()
        if not ticker_symbol:
            return {"error": "No ticker provided. Pass a 'ticker' argument, e.g. AAPL."}

        try:
            ticker = yf.Ticker(ticker_symbol)
            info: Dict[str, Any] = {}
            try:
                info = ticker.info or {}
            except Exception as exc:  # noqa: BLE001 - info can be flaky
                logger.warning("info() failed for %s: %s", ticker_symbol, exc)

            # Latest close from a short history is more reliable than info price.
            hist = ticker.history(period="5d")
            last_close = _num(hist["Close"].iloc[-1]) if not hist.empty else None
            prev_close = _num(hist["Close"].iloc[-2]) if len(hist) > 1 else None

            day_change_pct = None
            if last_close and prev_close:
                day_change_pct = round((last_close - prev_close) / prev_close * 100, 2)

            result: Dict[str, Any] = {
                "ticker": ticker_symbol,
                "company_name": info.get("longName") or info.get("shortName"),
                "currency": info.get("currency"),
                "last_price": last_close,
                "previous_close": prev_close,
                "day_change_pct": day_change_pct,
                "fifty_two_week_high": _num(info.get("fiftyTwoWeekHigh")),
                "fifty_two_week_low": _num(info.get("fiftyTwoWeekLow")),
                "market_cap": info.get("marketCap"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "key_metrics": {
                    "pe_ratio": _num(info.get("trailingPE")),
                    "forward_pe": _num(info.get("forwardPE")),
                    "eps": _num(info.get("trailingEps")),
                    "price_to_book": _num(info.get("priceToBook")),
                    "dividend_yield": _num(info.get("dividendYield")),
                    "profit_margin": _num(info.get("profitMargins")),
                    "return_on_equity": _num(info.get("returnOnEquity")),
                    "beta": _num(info.get("beta")),
                },
            }

            # Compact statement snapshot: most recent reporting period only.
            try:
                income = ticker.income_stmt
                if income is not None and not income.empty:
                    latest = income.iloc[:, 0]
                    result["latest_income_statement"] = {
                        "period": str(income.columns[0].date()),
                        "total_revenue": _num(latest.get("Total Revenue")),
                        "gross_profit": _num(latest.get("Gross Profit")),
                        "operating_income": _num(latest.get("Operating Income")),
                        "net_income": _num(latest.get("Net Income")),
                    }
            except Exception as exc:  # noqa: BLE001
                logger.warning("income_stmt failed for %s: %s", ticker_symbol, exc)

            return result

        except Exception as exc:  # noqa: BLE001
            logger.exception("Market data lookup failed for %s", ticker_symbol)
            return {"error": f"Could not fetch market data for {ticker_symbol}: {exc}"}

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        # yfinance is blocking I/O, so run it off the event loop.
        return await asyncio.to_thread(self.invoke, args, sly_data)
