"""Technical Analysis coded tool for the Financial Research Team agent network.

Computes RSI, MACD and moving averages from price history. Pure pandas — no
extra services or API keys required.
"""

import asyncio
import logging
from typing import Any, Dict

import pandas as pd
import yfinance as yf

from neuro_san.interfaces.coded_tool import CodedTool

logger = logging.getLogger(__name__)


def _last(series: pd.Series) -> Any:
    value = series.dropna()
    return round(float(value.iloc[-1]), 4) if not value.empty else None


class TechnicalAnalysis(CodedTool):
    """Return RSI(14), MACD(12,26,9) and SMA/EMA values for a ticker."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        ticker_symbol = str(args.get("ticker", "")).strip().upper()
        period = str(args.get("period", "6mo"))
        if not ticker_symbol:
            return {"error": "No ticker provided. Pass a 'ticker' argument, e.g. AAPL."}

        try:
            hist = yf.Ticker(ticker_symbol).history(period=period)
            if hist.empty or len(hist) < 35:
                return {"error": f"Not enough price history for {ticker_symbol}."}

            close = hist["Close"]

            # --- Moving averages ---
            sma_20 = close.rolling(window=20).mean()
            sma_50 = close.rolling(window=50).mean()
            sma_200 = close.rolling(window=200).mean()
            ema_12 = close.ewm(span=12, adjust=False).mean()
            ema_26 = close.ewm(span=26, adjust=False).mean()

            # --- RSI (14), Wilder's smoothing ---
            delta = close.diff()
            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)
            avg_gain = gain.ewm(alpha=1 / 14, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1 / 14, adjust=False).mean()
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            rsi_latest = _last(rsi)

            # --- MACD (12, 26, 9) ---
            macd_line = ema_12 - ema_26
            signal_line = macd_line.ewm(span=9, adjust=False).mean()
            histogram = macd_line - signal_line

            # --- Lightweight interpretation to anchor the LLM ---
            signals = []
            if rsi_latest is not None:
                if rsi_latest >= 70:
                    signals.append("RSI signals overbought (>=70)")
                elif rsi_latest <= 30:
                    signals.append("RSI signals oversold (<=30)")
                else:
                    signals.append("RSI is neutral")
            if _last(macd_line) is not None and _last(signal_line) is not None:
                if _last(macd_line) > _last(signal_line):
                    signals.append("MACD is bullish (line above signal)")
                else:
                    signals.append("MACD is bearish (line below signal)")
            if _last(sma_50) and _last(sma_200):
                if _last(sma_50) > _last(sma_200):
                    signals.append("Golden cross posture (SMA50 > SMA200)")
                else:
                    signals.append("Death cross posture (SMA50 < SMA200)")

            return {
                "ticker": ticker_symbol,
                "period": period,
                "last_price": _last(close),
                "rsi_14": rsi_latest,
                "macd": {
                    "macd_line": _last(macd_line),
                    "signal_line": _last(signal_line),
                    "histogram": _last(histogram),
                },
                "moving_averages": {
                    "sma_20": _last(sma_20),
                    "sma_50": _last(sma_50),
                    "sma_200": _last(sma_200),
                    "ema_12": _last(ema_12),
                    "ema_26": _last(ema_26),
                },
                "interpretation": signals,
            }

        except Exception as exc:  # noqa: BLE001
            logger.exception("Technical analysis failed for %s", ticker_symbol)
            return {"error": f"Could not compute indicators for {ticker_symbol}: {exc}"}

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return await asyncio.to_thread(self.invoke, args, sly_data)
