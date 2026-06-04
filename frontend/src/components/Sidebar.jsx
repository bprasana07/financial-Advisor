export default function Sidebar({ open, onClose, onClear }) {
  return (
    <>
      {open && <div className="sidebar-backdrop" onClick={onClose} />}
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="sidebar-header">
          <span className="sidebar-logo">📈 FinBot</span>
          <button className="sidebar-close" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <nav className="sidebar-nav">
          <div className="sidebar-section">About</div>
          <p className="sidebar-text">
            FinBot is a multi-agent AI financial research system powered by Neuro SAN Studio.
            One coordinator orchestrates five specialist agents in parallel:
          </p>
          <ul className="agent-list">
            <li>
              <span className="agent-icon">🎯</span>
              <div><strong>Coordinator Agent</strong><br /><small>Orchestrates the full research workflow</small></div>
            </li>
            <li>
              <span className="agent-icon">💹</span>
              <div><strong>Market Data Agent</strong><br /><small>Stock prices, financials, key metrics (yfinance)</small></div>
            </li>
            <li>
              <span className="agent-icon">📰</span>
              <div><strong>News Agent</strong><br /><small>Latest company news & earnings (NewsAPI / yfinance)</small></div>
            </li>
            <li>
              <span className="agent-icon">📊</span>
              <div><strong>Technical Analysis Agent</strong><br /><small>RSI, MACD, SMA, Bollinger Bands, ATR</small></div>
            </li>
            <li>
              <span className="agent-icon">⚠️</span>
              <div><strong>Risk Agent</strong><br /><small>Volatility, drawdown, Sharpe, beta, VaR</small></div>
            </li>
            <li>
              <span className="agent-icon">📝</span>
              <div><strong>Report Writer Agent</strong><br /><small>Professional investment summary report</small></div>
            </li>
          </ul>

          <div className="sidebar-section">Data Sources</div>
          <ul className="agent-list">
            <li><span className="agent-icon">📦</span><div><strong>yfinance</strong><br /><small>Free — no API key required</small></div></li>
            <li><span className="agent-icon">📡</span><div><strong>NewsAPI.org</strong><br /><small>Optional — set NEWSAPI_KEY in .env</small></div></li>
          </ul>

          <div className="sidebar-section">Session</div>
          <button className="sidebar-action danger" onClick={() => { onClear(); onClose() }}>
            🗑️ Clear conversation
          </button>
        </nav>

        <div className="sidebar-footer">
          <a href="https://github.com/cognizant-ai-lab/neuro-san-studio" target="_blank" rel="noreferrer">
            Neuro SAN Studio ↗
          </a>
        </div>
      </aside>
    </>
  )
}
