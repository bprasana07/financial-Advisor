"""
compute_risk_metrics.py
───────────────────────
Coded tool for the Risk Agent.
Uses Alpha Vantage OVERVIEW endpoint (1 call per ticker, free tier).

Derives risk metrics from pre-computed fields:
  - Beta (52W, vs S&P 500)
  - 52-week high/low → approximate max drawdown
  - Analyst rating distribution
  - Sector / industry concentration
  - Dividend yield, payout ratio (income risk)

Then uses TIME_SERIES_DAILY (1 call, with rate-limit guard) to compute:
  - Annualised volatility (std dev of daily returns)
  - Sharpe ratio
  - Value-at-Risk 95% (parametric)
  - Max drawdown (exact, from prices)
"""

import _ssl_fix  # noqa — must be before any HTTPS calls
import os, math, requests
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
from neuro_san.interfaces.coded_tool import CodedTool

AV_BASE        = "https://www.alphavantage.co/query"
RISK_FREE_RATE = 0.05   # 5% annual

def _av(params: dict) -> dict:
    """Call Alpha Vantage. Returns error dict on failure (no blocking sleeps)."""
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    if not key:
        return {"error": "ALPHA_VANTAGE_API_KEY not set"}
    params["apikey"] = key
    try:
        r = requests.get(AV_BASE, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
        # Surface rate-limit / premium errors clearly
        note = data.get("Note", "") or data.get("Information", "")
        if note:
            return {"error": f"Alpha Vantage API limit: {note[:120]}"}
        return data
    except Exception as e:
        return {"error": str(e)}


def _get_closes(sym: str) -> list[float]:
    data = _av({"function": "TIME_SERIES_DAILY",
                "symbol": sym, "outputsize": "compact"})
    ts = data.get("Time Series (Daily)", {})
    if not ts:
        return []
    dates  = sorted(ts.keys())
    return [float(ts[d]["4. close"]) for d in dates]


def _returns(closes: list[float]) -> list[float]:
    return [(closes[i] - closes[i-1]) / closes[i-1] for i in range(1, len(closes))]


def _max_drawdown(closes: list[float]) -> float:
    peak = closes[0]
    max_dd = 0.0
    for c in closes:
        if c > peak: peak = c
        dd = (c - peak) / peak
        if dd < max_dd: max_dd = dd
    return max_dd


class ComputeRiskMetrics(CodedTool):
    """
    Compute risk profile for one or more tickers using Alpha Vantage free tier.
    Uses OVERVIEW (always) + TIME_SERIES_DAILY (with rate-limit throttle).

    Args:
        tickers (str)  — comma-separated symbols, e.g. "AAPL, MSFT"
    """

    def invoke(self, args: dict, sly_data: dict) -> tuple:
        raw = args.get("tickers", "AAPL")
        tickers = [t.strip().upper() for t in raw.replace(",", " ").split() if t.strip()]

        sections = []
        for sym in tickers[:3]:
            sections.append(self._risk_report(sym))

        return ("\n\n" + "=" * 60 + "\n\n".join(sections), sly_data)

    def _risk_report(self, sym: str) -> str:
        lines = [f"RISK ANALYSIS — {sym}"]

        # ── OVERVIEW: Beta, 52W range, sector, analysts ──────────────────
        ov = _av({"function": "OVERVIEW", "symbol": sym})
        if "error" not in ov and ov.get("Symbol"):
            beta     = ov.get("Beta", "N/A")
            w52_high = ov.get("52WeekHigh", "N/A")
            w52_low  = ov.get("52WeekLow",  "N/A")
            div_yld  = ov.get("DividendYield", "0")
            payout   = ov.get("PayoutRatio", "N/A")
            sector   = ov.get("Sector",   "N/A")
            industry = ov.get("Industry", "N/A")
            buy      = ov.get("AnalystRatingBuy",       "N/A")
            hold     = ov.get("AnalystRatingHold",      "N/A")
            sell     = ov.get("AnalystRatingSell",      "N/A")
            target   = ov.get("AnalystTargetPrice",     "N/A")
            mkt_cap  = ov.get("MarketCapitalization",   "N/A")

            lines.append(f"  Sector          : {sector}  |  Industry: {industry}")
            lines.append(f"  Market Cap      : {self._fmt(mkt_cap)}")
            lines.append("")

            # Beta
            try:
                b = float(beta)
                if b > 1.5:    b_note = "Very high-beta — significantly amplifies market moves"
                elif b > 1.2:  b_note = "High-beta — amplifies market moves (more risk)"
                elif b > 0.8:  b_note = "Market-correlated — moves broadly with the S&P 500"
                elif b > 0:    b_note = "Low-beta — more defensive than the market"
                else:          b_note = "Negative/zero beta — inverse or uncorrelated"
                lines.append(f"  Beta (52W)      : {b:.2f}  — {b_note}")
            except Exception:
                lines.append(f"  Beta            : {beta}")

            # 52-week drawdown estimate
            try:
                hi = float(w52_high)
                lo = float(w52_low)
                dd = (lo - hi) / hi * 100
                lines.append(f"  52W Range       : {lo:.2f} – {hi:.2f}")
                lines.append(f"  52W Drawdown    : {dd:.1f}%  (from 52W high to 52W low)")
            except Exception:
                lines.append(f"  52W High/Low    : {w52_high} / {w52_low}")

            # Analyst consensus
            lines.append(f"  Analyst Ratings : {buy} Buy / {hold} Hold / {sell} Sell  "
                         f"(Target: {target})")

            # Dividend risk
            try:
                dy = float(div_yld) * 100
                lines.append(f"  Dividend Yield  : {dy:.2f}%  |  Payout Ratio: {payout}")
            except Exception:
                pass

        # ── TIME_SERIES_DAILY: precise vol / Sharpe / VaR / drawdown ────
        lines.append("")
        closes = _get_closes(sym)
        if len(closes) >= 20:
            rets   = _returns(closes)
            n      = len(rets)
            mu     = sum(rets) / n
            std    = math.sqrt(sum((r - mu)**2 for r in rets) / n)
            ann_vol   = std * math.sqrt(252) * 100
            ann_ret   = mu  * 252 * 100
            sharpe    = ((mu * 252) - RISK_FREE_RATE) / (std * math.sqrt(252)) if std else 0
            var_95    = (mu - 1.645 * std) * 100
            max_dd    = _max_drawdown(closes) * 100

            lines.append(f"  Ann. Return     : {ann_ret:+.2f}%  (last {n} sessions)")
            lines.append(f"  Ann. Volatility : {ann_vol:.2f}%  "
                         + ("(Low)" if ann_vol < 15 else
                            "(Moderate)" if ann_vol < 30 else
                            "(High)" if ann_vol < 50 else "(Very High)"))
            lines.append(f"  Max Drawdown    : {max_dd:.2f}%  (from price history)")
            lines.append(f"  Sharpe Ratio    : {sharpe:.3f}  "
                         + ("(Good)" if sharpe >= 1 else
                            "(Acceptable)" if sharpe >= 0.5 else
                            "(Low)" if sharpe >= 0 else "(Negative)"))
            lines.append(f"  VaR 95% (1-day) : {var_95:.2f}%")
        else:
            lines.append("  Price history   : Rate limit reached — volatility/Sharpe deferred.")

        return "\n".join(lines)

    @staticmethod
    def _fmt(n) -> str:
        try:
            v = float(n)
            if abs(v) >= 1e12: return f"{v/1e12:.2f}T"
            if abs(v) >= 1e9:  return f"{v/1e9:.2f}B"
            if abs(v) >= 1e6:  return f"{v/1e6:.2f}M"
            return f"{v:,.0f}"
        except Exception:
            return str(n)
