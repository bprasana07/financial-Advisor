"""
compute_technical_analysis.py
──────────────────────────────
Coded tool for the Technical Analysis Agent.

Uses ONE Alpha Vantage call (TIME_SERIES_DAILY_ADJUSTED) per ticker,
then computes all indicators locally — no rate-limit issues.

Indicators: RSI(14), MACD(12/26/9), SMA20/50/200, EMA20,
            Bollinger Bands(20,2σ), ATR(14), Support/Resistance
"""

import _ssl_fix  # noqa — must be before any HTTPS calls
import os, math, statistics
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

import requests
from neuro_san.interfaces.coded_tool import CodedTool

AV_BASE = "https://www.alphavantage.co/query"


def _get_daily(sym: str) -> tuple[list, list, list, list]:
    """Return (dates, closes, highs, lows) sorted oldest→newest."""
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    if not key:
        return [], [], [], []
    params = {"function": "TIME_SERIES_DAILY",
              "symbol": sym, "outputsize": "compact", "apikey": key}
    try:
        r = requests.get(AV_BASE, params=params, timeout=15)
        r.raise_for_status()
        ts = r.json().get("Time Series (Daily)", {})
        dates  = sorted(ts.keys())
        closes = [float(ts[d]["4. close"]) for d in dates]
        highs  = [float(ts[d]["2. high"]) for d in dates]
        lows   = [float(ts[d]["3. low"])  for d in dates]
        return dates, closes, highs, lows
    except Exception:
        return [], [], [], []


# ── Local indicator functions ─────────────────────────────────────────────────

def _rsi(closes: list, period: int = 14) -> float | None:
    if len(closes) < period + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i-1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period-1) + gains[i]) / period
        avg_loss = (avg_loss * (period-1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _ema(closes: list, span: int) -> list:
    k = 2 / (span + 1)
    emas = [closes[0]]
    for c in closes[1:]:
        emas.append(c * k + emas[-1] * (1 - k))
    return emas


def _sma(closes: list, period: int) -> float | None:
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


def _macd(closes: list):
    if len(closes) < 26:
        return None, None, None
    ema12  = _ema(closes, 12)
    ema26  = _ema(closes, 26)
    macd   = [e12 - e26 for e12, e26 in zip(ema12, ema26)]
    signal = _ema(macd[25:], 9)   # signal starts after 26 periods
    hist   = [m - s for m, s in zip(macd[25 + len(macd[25:]) - len(signal):], signal)]
    return macd[-1], signal[-1], hist[-1]


def _bbands(closes: list, period: int = 20, n_std: float = 2.0):
    if len(closes) < period:
        return None, None, None
    window = closes[-period:]
    mid    = sum(window) / period
    std    = statistics.stdev(window)
    return mid + n_std * std, mid, mid - n_std * std


def _atr(highs: list, lows: list, closes: list, period: int = 14) -> float | None:
    if len(closes) < period + 1:
        return None
    trs = []
    for i in range(1, len(closes)):
        tr = max(highs[i] - lows[i],
                 abs(highs[i] - closes[i-1]),
                 abs(lows[i]  - closes[i-1]))
        trs.append(tr)
    if len(trs) < period:
        return None
    return sum(trs[-period:]) / period


# ── Coded Tool ────────────────────────────────────────────────────────────────

class ComputeTechnicalAnalysis(CodedTool):
    """
    Compute RSI, MACD, SMAs, Bollinger Bands, ATR for given tickers.
    Uses 1 Alpha Vantage API call per ticker.

    Args:
        tickers  (str) — comma-separated symbols, e.g. "AAPL, TSLA"
        period   (str) — ignored (always uses last 100 daily bars)
    """

    def invoke(self, args: dict, sly_data: dict) -> tuple:
        raw = args.get("tickers", "AAPL")
        tickers = [t.strip().upper() for t in raw.replace(",", " ").split() if t.strip()]

        results = []
        for sym in tickers[:4]:
            results.append(self._analyze(sym))

        return ("\n\n" + "=" * 60 + "\n\n".join(results), sly_data)

    def _analyze(self, sym: str) -> str:
        dates, closes, highs, lows = _get_daily(sym)
        if not closes:
            return f"TECHNICAL ANALYSIS — {sym}: No data returned (check ALPHA_VANTAGE_API_KEY or rate limit)."

        n   = len(closes)
        cur = closes[-1]
        lines = [f"TECHNICAL ANALYSIS — {sym}  ({n} daily sessions, last: {dates[-1]})"]
        lines.append(f"  Current Close  : {cur:.2f}")

        # RSI
        rsi = _rsi(closes)
        if rsi is not None:
            tag = "OVERBOUGHT" if rsi >= 70 else "OVERSOLD" if rsi <= 30 else "Neutral"
            lines.append(f"  RSI(14)        : {rsi:.1f}  → {tag}")

        # MACD
        macd_v, signal_v, hist_v = _macd(closes)
        if macd_v is not None:
            cross = "Bullish (MACD > Signal)" if macd_v > signal_v else "Bearish (MACD < Signal)"
            lines.append(f"  MACD           : {macd_v:.4f}  Signal: {signal_v:.4f}  Hist: {hist_v:.4f}")
            lines.append(f"  MACD Signal    : {cross}")

        # SMAs
        for p in [20, 50, 200]:
            v = _sma(closes, p)
            rel = ""
            if v:
                pct = (cur / v - 1) * 100
                rel = f"  (price {'+' if pct >= 0 else ''}{pct:.1f}% vs SMA)"
            lines.append(f"  SMA{p:<3}          : {f'{v:.2f}' if v else 'N/A (insufficient data)'}{rel}")

        # Golden / Death Cross
        sma50  = _sma(closes, 50)
        sma200 = _sma(closes, 200)
        if sma50 and sma200:
            cross = "Golden Cross (SMA50 > SMA200) — Bullish long-term" if sma50 > sma200 \
                    else "Death Cross (SMA50 < SMA200) — Bearish long-term"
            lines.append(f"  Cross Signal   : {cross}")

        # EMA(20)
        ema20 = _ema(closes, 20)[-1]
        lines.append(f"  EMA(20)        : {ema20:.2f}")

        # Bollinger Bands
        upper, mid, lower = _bbands(closes)
        if upper:
            if cur >= upper:    bb_note = "Price at/above upper band — overbought zone"
            elif cur <= lower:  bb_note = "Price at/below lower band — oversold zone"
            else:
                pct_b = (cur - lower) / (upper - lower) * 100
                bb_note = f"%B = {pct_b:.1f}% (0%=lower, 100%=upper)"
            lines.append(f"  Bollinger Bands: Upper={upper:.2f}  Mid={mid:.2f}  Lower={lower:.2f}")
            lines.append(f"  BB Signal      : {bb_note}")

        # ATR
        atr = _atr(highs, lows, closes)
        if atr:
            lines.append(f"  ATR(14)        : {atr:.2f}  ({atr/cur*100:.2f}% of price — daily volatility)")

        # Support / Resistance (20-day high/low)
        support    = min(lows[-20:])
        resistance = max(highs[-20:])
        lines.append(f"  Support(20d)   : {support:.2f}  |  Resistance(20d): {resistance:.2f}")

        # Overall signal
        bulls, bears = 0, 0
        if rsi is not None:
            bulls += 1 if rsi < 70 and rsi > 50 else 0
            bears += 1 if rsi < 50 else 0
        if macd_v is not None:
            bulls += 1 if macd_v > signal_v else 0
            bears += 1 if macd_v < signal_v else 0
        if sma50 and cur > sma50:  bulls += 1
        elif sma50:                bears += 1
        if sma200 and cur > sma200: bulls += 1
        elif sma200:                bears += 1

        total = bulls + bears
        if total:
            overall = "BULLISH" if bulls/total >= 0.75 else "BEARISH" if bears/total >= 0.75 else "NEUTRAL/MIXED"
            lines.append(f"\n  Overall Signal : {overall}  ({bulls} bullish vs {bears} bearish indicators)")

        return "\n".join(lines)
