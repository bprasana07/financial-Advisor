# Financial Research Team — Neuro SAN agent network

A coordinator-orchestrated multi-agent network with **real coded tools** (no demo
mode). Five specialists feed a report writer:

```
User → coordinator_agent
        ├── market_data_agent       → fetch_market_data         (yfinance)
        ├── news_agent              → fetch_company_news         (yfinance / Alpha Vantage)
        ├── technical_analysis_agent→ compute_technical_indicators (RSI, MACD, MAs)
        ├── risk_agent              → compute_risk_metrics       (vol, drawdown, beta)
        └── report_writer_agent     → LLM synthesis (final summary)
```

## 1. File placement (inside your neuro-san-studio repo)

```
neuro-san-studio/
├── registries/
│   ├── manifest.hocon                                  ← financial_research_team = true
│   └── generated/
│       └── financial_research_team.hocon               ← from this bundle
└── coded_tools/
    └── generated/
        └── financial_research_team/                    ← folder name MUST match the .hocon name
            ├── __init__.py
            ├── market_data_tool.py
            ├── news_tool.py
            ├── technical_analysis_tool.py
            └── risk_tool.py
```

The coded-tool folder name must match the HOCON file name (minus `.hocon`). Neuro SAN
uses that to scope the tools to this network, which is why the `class` references in
the HOCON are bare module names (e.g. `market_data_tool.MarketData`).

## 2. Install dependencies

```bash
pip install -r requirements-financial.txt
```

## 3. (Optional) API keys

Everything works key-free via yfinance. For richer news with sentiment:

```bash
export ALPHAVANTAGE_API_KEY=your_key   # optional; news_tool falls back to yfinance
```

Your LLM key (e.g. `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`) is set the same way you
already do for your other Neuro SAN networks (via `registries/llm_config.hocon`).

## 4. Run

```bash
# from the repo root
export PYTHONPATH=`pwd`        # Windows: set PYTHONPATH=%cd%
python -m run                  # starts the neuro-san server + built-in web client
```

The built-in web client (nsflow) gives you an instant UI — pick
`financial_research_team` and start chatting. Use this to confirm the agents and
tools work before wiring the custom frontend.

## 5. Custom frontend

`frontend/index.html` is a standalone branded UI that streams from the neuro-san
HTTP API:

```
POST {server}/api/v1/financial_research_team/streaming_chat
body: { "user_message": { "text": "..." } }
```

Open it directly, or serve it: `python -m http.server 3000 --directory frontend`.

**CORS note:** browsers block cross-origin calls (frontend on :3000 → server on
:8080) unless the server sends CORS headers. Easiest options: serve the HTML from
the same origin as the neuro-san HTTP server, put a small reverse proxy in front,
or enable CORS on the server. For a first run, the built-in web client (step 4)
sidesteps this entirely.

## Try

- "Give me a full investment analysis on AAPL."
- "Compare NVDA and AMD: prices, technicals, news and risk."
- "Is TSLA overbought right now, and how risky is it versus the S&P 500?"
