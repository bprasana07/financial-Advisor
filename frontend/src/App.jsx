import { useState, useRef, useEffect, useCallback } from 'react'
import ChatWindow from './components/ChatWindow'
import Sidebar from './components/Sidebar'
import TickerStrip from './components/TickerStrip'
import Dashboard from './components/Dashboard'
import './App.css'

const WELCOME = {
  id: 'welcome',
  role: 'assistant',
  text: "Hi! I'm **FinBot**, your AI-powered Financial Research Team.\n\nI coordinate 5 specialist agents to deliver comprehensive investment analysis:\n> **Market Data** · **News** · **Technical Analysis** · **Risk Assessment** · **Report Writer**\n\nTry something like:\n> *\"Analyse AAPL, MSFT and GOOGL — prices, RSI, news, risk and a full investment report.\"*\n> *\"What is the technical outlook for Tesla (TSLA) and Nvidia (NVDA)?\"*\n> *\"Give me a risk assessment for the energy sector: XOM, CVX, BP.\"*",
  timestamp: new Date(),
}

const WS_BASE = 'ws://localhost:5501/api/v1/ws/chat'
const CONFIG_URL = '/nsapi/api/v1/set_ns_config'

export default function App() {
  const [messages, setMessages] = useState([WELCOME])
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [dashboardOpen, setDashboardOpen] = useState(false)
  const [connected, setConnected] = useState(false)

  const sessionId = useRef(crypto.randomUUID())
  const wsRef = useRef(null)
  const pendingRef = useRef(false)

  useEffect(() => {
    initSession()
    return () => wsRef.current?.close()
  }, [])

  async function initSession() {
    try {
      await fetch(CONFIG_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          NEURO_SAN_CONNECTION_TYPE: 'http',
          NEURO_SAN_SERVER_HOST: 'localhost',
          NEURO_SAN_SERVER_PORT: 5500,
        }),
      })
    } catch {
      // server may already have config — continue
    }
    openWebSocket()
  }

  const openWebSocket = useCallback(() => {
    const url = `${WS_BASE}/financial_research_team/${sessionId.current}`
    const ws = new WebSocket(url)

    ws.onopen = () => setConnected(true)

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        const msg = data?.message
        if (!msg) return
        if (typeof msg === 'object' && msg.type !== 'AI') return

        const text = typeof msg === 'string' ? msg : msg.text ?? JSON.stringify(msg)
        if (!text?.trim()) return

        setMessages(prev => [
          ...prev,
          { id: crypto.randomUUID(), role: 'assistant', text, timestamp: new Date() },
        ])
        setLoading(false)
        pendingRef.current = false
      } catch {
        // ignore parse errors on non-JSON frames
      }
    }

    ws.onerror = () => {
      setConnected(false)
      setLoading(false)
      pendingRef.current = false
      setMessages(prev => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: 'error',
          text: '**WebSocket error.** Make sure the Financial Research Team backend is running (`python run.py`).',
          timestamp: new Date(),
        },
      ])
    }

    ws.onclose = () => setConnected(false)
    wsRef.current = ws
  }, [])

  function sendMessage(text) {
    if (!text.trim() || loading) return

    setMessages(prev => [
      ...prev,
      { id: crypto.randomUUID(), role: 'user', text, timestamp: new Date() },
    ])
    setLoading(true)
    pendingRef.current = true

    const ws = wsRef.current
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      setMessages(prev => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: 'error',
          text: '**Not connected.** Refresh the page and ensure the backend is running.',
          timestamp: new Date(),
        },
      ])
      setLoading(false)
      return
    }

    ws.send(JSON.stringify({ message: text }))
  }

  function clearChat() {
    wsRef.current?.close()
    sessionId.current = crypto.randomUUID()
    setMessages([WELCOME])
    setLoading(false)
    setConnected(false)
    setTimeout(openWebSocket, 100)
  }

  return (
    <div className="app-root">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} onClear={clearChat} />
      <Dashboard
        open={dashboardOpen}
        onClose={() => setDashboardOpen(false)}
        messages={messages}
        connected={connected}
        loading={loading}
      />
      <div className="main-panel">
        <header className="app-header">
          <button className="hamburger" onClick={() => setSidebarOpen(o => !o)} aria-label="Toggle sidebar">
            <span /><span /><span />
          </button>
          <div className="brand">
            <span className="brand-emoji">📈</span>
            <div>
              <div className="brand-name">FinBot</div>
              <div className="brand-sub">AI Financial Research Team</div>
            </div>
          </div>
          <div className="status-pill" data-active={loading}>
            <span className="status-dot" />
            {loading ? 'Analysing…' : connected ? 'Ready' : 'Connecting…'}
          </div>
          <button
            className="dashboard-btn"
            onClick={() => setDashboardOpen(true)}
            title="Open system dashboard"
            aria-label="Open system dashboard"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="3" width="7" height="7" rx="1"/>
              <rect x="14" y="3" width="7" height="7" rx="1"/>
              <rect x="3" y="14" width="7" height="7" rx="1"/>
              <rect x="14" y="14" width="7" height="7" rx="1"/>
            </svg>
          </button>
        </header>
        <TickerStrip />
        <ChatWindow messages={messages} loading={loading} onSend={sendMessage} />
      </div>
    </div>
  )
}
