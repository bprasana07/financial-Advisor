"""Risk coded tool for the Financial Research Team agent network.

Computes annualised volatility, maximum drawdown, Sharpe ratio, and beta
versus a benchmark, plus the holding's sector for exposure context.
"""

import asyncio
import logging
from typing import Any, Dict

import numpy as np
import yfinance as yf

from neuro_san.interfaces.coded_tool import CodedTool

logger = logging.getLogger(__name__)

TRADING_DAYS = 252


class RiskMetrics(CodedTool):
    """Return volatility, drawdown, Sharpe and beta for a ticker."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        ticker_symbol = str(args.get("ticker", "")).strip().upper()
        period = str(args.get("period", "1y"))
        benchmark_symbol = str(args.get("benchmark", "^GSPC")).strip().upper()
        if not ticker_symbol:
            return {"error": "No ticker provided. Pass a 'ticker' argument, e.g. AAPL."}

        try:
            ticker = yf.Ticker(ticker_symbol)
            hist = ticker.history(period=period)
            if hist.empty or len(hist) < 30:
                return {"error": f"Not enough price history for {ticker_symbol}."}

            close = hist["Close"]
            returns = close.pct_change().dropna()

            # Annualised volatility.
            volatility = float(returns.std() * np.sqrt(TRADING_DAYS))

            # Maximum drawdown.
            cumulative = (1 + returns).cumprod()
            running_max = cumulative.cummax()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = float(drawdown.min())

            # Sharpe ratio (risk-free rate assumed 0 for simplicity).
            mean_daily = float(returns.mean())
            sharpe = (
                (mean_daily * TRADING_DAYS) / volatility if volatility else None
            )

            # Beta vs benchmark.
            beta = None
            try:
                bench = yf.Ticker(benchmark_symbol).history(period=period)["Close"]
                bench_returns = bench.pct_change().dropna()
                aligned = returns.align(bench_returns, join="inner")
                if len(aligned[0]) > 2:
                    cov = np.cov(aligned[0], aligned[1])
                    beta = float(cov[0, 1] / cov[1, 1]) if cov[1, 1] else None
            except Exception as exc:  # noqa: BLE001
                logger.warning("Beta calc failed for %s: %s", ticker_symbol, exc)

            sector = None
            try:
                sector = (ticker.info or {}).get("sector")
            except Exception:  # noqa: BLE001
                pass

            # Simple qualitative band for the LLM to anchor on.
            if volatility < 0.20:
                vol_band = "low"
            elif volatility < 0.40:
                vol_band = "moderate"
            else:
                vol_band = "high"

            return {
                "ticker": ticker_symbol,
                "period": period,
                "annualised_volatility": round(volatility, 4),
                "volatility_band": vol_band,
                "max_drawdown_pct": round(max_drawdown * 100, 2),
                "sharpe_ratio": round(sharpe, 3) if sharpe is not None else None,
                "beta_vs_benchmark": round(beta, 3) if beta is not None else None,
                "benchmark": benchmark_symbol,
                "sector_exposure": sector,
            }

        except Exception as exc:  # noqa: BLE001
            logger.exception("Risk analysis failed for %s", ticker_symbol)
            return {"error": f"Could not compute risk metrics for {ticker_symbol}: {exc}"}

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return await asyncio.to_thread(self.invoke, args, sly_data)
