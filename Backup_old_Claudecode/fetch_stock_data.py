"""
fetch_stock_data.py
───────────────────
Coded tool for the Market Data Agent.
Uses Alpha Vantage API (free tier: 25 req/day, or 500/day premium).

Required: ALPHA_VANTAGE_API_KEY in .env
"""

import _ssl_fix  # noqa — must be before any HTTPS calls
import os, json, requests
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
from neuro_san.interfaces.coded_tool import CodedTool

AV_BASE = "https://www.alphavantage.co/query"


def _av(params: dict) -> dict:
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    if not key:
        return {"error": "ALPHA_VANTAGE_API_KEY not set"}
    params["apikey"] = key
    try:
        r = requests.get(AV_BASE, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}


def _fmt(n) -> str:
    if n is None: return "N/A"
    try:
        v = float(n)
        if abs(v) >= 1e12: return f"{v/1e12:.2f}T"
        if abs(v) >= 1e9:  return f"{v/1e9:.2f}B"
        if abs(v) >= 1e6:  return f"{v/1e6:.2f}M"
        return f"{v:,.2f}"
    except Exception:
        return str(n)


class FetchStockData(CodedTool):
    """
    Fetch stock prices, key financial metrics and price history.

    Args:
        tickers (str)  — comma-separated symbols, e.g. "AAPL, MSFT"
        period  (str)  — "daily" | "weekly" (default "daily")
        outputsize (str) — "compact" (last 100) | "full" (default "compact")
    """

    def invoke(self, args: dict, sly_data: dict) -> tuple:
        raw = args.get("tickers", "AAPL")
        tickers = [t.strip().upper() for t in raw.replace(",", " ").split() if t.strip()]
        period     = args.get("period", "daily").lower()
        outputsize = args.get("outputsize", "compact")

        sections = []
        for sym in tickers[:5]:
            sections.append(self._report(sym, period, outputsize))

        return ("\n\n" + "=" * 60 + "\n\n".join(sections), sly_data)

    def _report(self, sym: str, period: str, outputsize: str) -> str:
        lines = [f"MARKET DATA — {sym}"]

        # ── 1. Global Quote (current price) ─────────────────────────────
        q = _av({"function": "GLOBAL_QUOTE", "symbol": sym})
        gq = q.get("Global Quote", {})
        if "error" in q:
            lines.append(f"  ERROR: {q['error']}")
            return "\n".join(lines)
        if not gq:
            lines.append("  No quote data returned (API limit may be reached).")
            return "\n".join(lines)

        price    = gq.get("05. price", "N/A")
        prev     = gq.get("08. previous close", "N/A")
        chg      = gq.get("09. change", "N/A")
        chg_pct  = gq.get("10. change percent", "N/A")
        vol      = gq.get("06. volume", "N/A")
        high     = gq.get("03. high", "N/A")
        low      = gq.get("04. low", "N/A")
        trade_dt = gq.get("07. latest trading day", "N/A")

        lines.append(f"  Date          : {trade_dt}")
        lines.append(f"  Price         : {price}  ({chg}, {chg_pct})")
        lines.append(f"  Day High/Low  : {high} / {low}")
        lines.append(f"  Prev Close    : {prev}")
        lines.append(f"  Volume        : {_fmt(vol)}")

        # ── 2. Company Overview (fundamentals) ───────────────────────────
        ov = _av({"function": "OVERVIEW", "symbol": sym})
        if "error" not in ov and ov.get("Symbol"):
            lines.append("")
            lines.append(f"  Name          : {ov.get('Name','N/A')} ({ov.get('Exchange','N/A')})")
            lines.append(f"  Sector        : {ov.get('Sector','N/A')}  |  Industry: {ov.get('Industry','N/A')}")
            lines.append(f"  Country       : {ov.get('Country','N/A')}")
            lines.append(f"  Market Cap    : {_fmt(ov.get('MarketCapitalization'))}")
            lines.append(f"  Shares Out    : {_fmt(ov.get('SharesOutstanding'))}")
            lines.append("")
            lines.append("  VALUATION METRICS:")
            lines.append(f"    P/E (TTM)   : {ov.get('TrailingPE','N/A')}")
            lines.append(f"    Fwd P/E     : {ov.get('ForwardPE','N/A')}")
            lines.append(f"    P/S (TTM)   : {ov.get('PriceToSalesRatioTTM','N/A')}")
            lines.append(f"    P/B         : {ov.get('PriceToBookRatio','N/A')}")
            lines.append(f"    EV/EBITDA   : {ov.get('EVToEBITDA','N/A')}")
            lines.append(f"    EPS (TTM)   : {ov.get('EPS','N/A')}")
            lines.append(f"    Div Yield   : {ov.get('DividendYield','N/A')}")
            lines.append(f"    Beta        : {ov.get('Beta','N/A')}")
            lines.append("")
            lines.append("  FINANCIALS (TTM):")
            lines.append(f"    Revenue     : {_fmt(ov.get('RevenueTTM'))}")
            lines.append(f"    Gross Profit: {_fmt(ov.get('GrossProfitTTM'))}")
            lines.append(f"    EBITDA      : {_fmt(ov.get('EBITDA'))}")
            lines.append(f"    Net Income  : {_fmt(ov.get('NetIncomeTTM', ov.get('NetIncomePerShare')))}")
            lines.append(f"    ROE         : {ov.get('ReturnOnEquityTTM','N/A')}")
            lines.append(f"    ROA         : {ov.get('ReturnOnAssetsTTM','N/A')}")
            lines.append(f"    Profit Mgn  : {ov.get('ProfitMargin','N/A')}")
            lines.append(f"    Op Margin   : {ov.get('OperatingMarginTTM','N/A')}")
            lines.append(f"    Debt/Equity : {ov.get('DebtToEquity', 'N/A')}")
            lines.append(f"    52W High    : {ov.get('52WeekHigh','N/A')}")
            lines.append(f"    52W Low     : {ov.get('52WeekLow','N/A')}")
            lines.append(f"    50D MA      : {ov.get('50DayMovingAverage','N/A')}")
            lines.append(f"    200D MA     : {ov.get('200DayMovingAverage','N/A')}")
            lines.append(f"    Analyst Tgt : {ov.get('AnalystTargetPrice','N/A')}")
            lines.append(f"    Rating      : {ov.get('AnalystRatingBuy','N/A')} Buy / "
                         f"{ov.get('AnalystRatingHold','N/A')} Hold / "
                         f"{ov.get('AnalystRatingSell','N/A')} Sell")

        return "\n".join(lines)
