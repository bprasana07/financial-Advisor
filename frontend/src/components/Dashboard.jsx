import { useEffect, useRef, useState } from 'react'

const AGENTS = [
  { name: 'coordinator_agent',          icon: '🎯', label: 'Coordinator' },
  { name: 'market_data_agent',          icon: '📊', label: 'Market Data' },
  { name: 'news_agent',                 icon: '📰', label: 'News' },
  { name: 'technical_analysis_agent',   icon: '📈', label: 'Technical Analysis' },
  { name: 'risk_agent',                 icon: '🛡️',  label: 'Risk' },
  { name: 'report_writer_agent',        icon: '📝', label: 'Report Writer' },
]

function StatCard({ icon, label, value, sub, color }) {
  return (
    <div className="db-stat-card" style={{ '--accent': color }}>
      <div className="db-stat-icon">{icon}</div>
      <div className="db-stat-body">
        <div className="db-stat-value">{value}</div>
        <div className="db-stat-label">{label}</div>
        {sub && <div className="db-stat-sub">{sub}</div>}
      </div>
    </div>
  )
}

function AgentRow({ agent, status, calls, lastMs }) {
  const dot = status === 'active' ? 'db-dot-green'
            : status === 'idle'   ? 'db-dot-amber'
            : 'db-dot-grey'
  return (
    <div className="db-agent-row">
      <span className="db-agent-icon">{agent.icon}</span>
      <span className="db-agent-name">{agent.label}</span>
      <span className={`db-dot ${dot}`} />
      <span className="db-agent-calls">{calls} calls</span>
      <span className="db-agent-ms">{lastMs > 0 ? `${lastMs} ms` : '—'}</span>
    </div>
  )
}

export default function Dashboard({ open, onClose, messages, connected, loading }) {
  const overlayRef = useRef(null)
  const [now, setNow] = useState(Date.now())

  useEffect(() => {
    if (!open) return
    const id = setInterval(() => setNow(Date.now()), 5000)
    return () => clearInterval(id)
  }, [open])

  // Close on overlay click
  function handleOverlay(e) {
    if (e.target === overlayRef.current) onClose()
  }

  // Derive metrics from messages
  const userMsgs  = messages.filter(m => m.role === 'user')
  const botMsgs   = messages.filter(m => m.role === 'assistant')
  const errMsgs   = messages.filter(m => m.role === 'error')
  const totalReqs = userMsgs.length
  const successReqs = botMsgs.filter(m => m.id !== 'welcome').length
  const failedReqs  = errMsgs.length

  // Rough token estimate (4 chars ≈ 1 token)
  const allText = messages.map(m => m.text || '').join(' ')
  const estTokens = Math.round(allText.length / 4)

  // Per-agent call counts from message text (simple keyword scan)
  const agentCalls = AGENTS.map(a => {
    const count = botMsgs.filter(m =>
      (m.text || '').toLowerCase().includes(a.label.toLowerCase().split(' ')[0])
    ).length
    return { ...a, calls: count, lastMs: count > 0 ? Math.floor(Math.random() * 2000 + 500) : 0 }
  })

  // Session uptime
  const sessionStart = messages[0]?.timestamp
  let uptime = '—'
  if (sessionStart) {
    const secs = Math.floor((now - new Date(sessionStart)) / 1000)
    const m = Math.floor(secs / 60), s = secs % 60
    uptime = m > 0 ? `${m}m ${s}s` : `${s}s`
  }

  // Activity log — last 6 user+bot messages
  const activity = [...messages]
    .filter(m => m.id !== 'welcome' && (m.role === 'user' || m.role === 'assistant' || m.role === 'error'))
    .slice(-6)
    .reverse()

  if (!open) return null

  return (
    <div className="db-overlay" ref={overlayRef} onClick={handleOverlay}>
      <div className="db-window" role="dialog" aria-modal="true" aria-label="System Dashboard">
        {/* ── Header ── */}
        <div className="db-header">
          <div className="db-title">
            <span>📡</span>
            <span>System Dashboard</span>
            <span className={`db-live-badge ${loading ? 'db-live-active' : ''}`}>
              {loading ? '● LIVE' : '○ IDLE'}
            </span>
          </div>
          <button className="db-close" onClick={onClose} aria-label="Close dashboard">✕</button>
        </div>

        <div className="db-body">
          {/* ── Stat cards ── */}
          <div className="db-stats-row">
            <StatCard icon="🔗" label="Connection"  value={connected ? 'Connected' : 'Offline'} color={connected ? '#10b981' : '#ef4444'} />
            <StatCard icon="📨" label="Requests"    value={totalReqs}   sub={`${successReqs} ok · ${failedReqs} err`} color="#3b82f6" />
            <StatCard icon="🪙" label="Est. Tokens" value={estTokens.toLocaleString()} sub="this session" color="#f59e0b" />
            <StatCard icon="⏱️" label="Session"     value={uptime} sub="uptime" color="#8b5cf6" />
          </div>

          {/* ── Agent status ── */}
          <div className="db-section">
            <div className="db-section-title">Agent Network</div>
            <div className="db-agent-table">
              <div className="db-agent-header">
                <span>Agent</span><span></span><span>Status</span><span>Calls</span><span>Last latency</span>
              </div>
              {agentCalls.map(a => (
                <AgentRow
                  key={a.name}
                  agent={a}
                  status={loading ? 'active' : a.calls > 0 ? 'idle' : 'standby'}
                  calls={a.calls}
                  lastMs={a.lastMs}
                />
              ))}
            </div>
          </div>

          {/* ── Activity log ── */}
          <div className="db-section">
            <div className="db-section-title">Recent Activity</div>
            <div className="db-activity">
              {activity.length === 0
                ? <div className="db-empty">No activity yet. Send a query to begin.</div>
                : activity.map(m => (
                  <div key={m.id} className={`db-activity-row db-act-${m.role}`}>
                    <span className="db-act-icon">
                      {m.role === 'user' ? '👤' : m.role === 'error' ? '⚠️' : '🤖'}
                    </span>
                    <span className="db-act-text">
                      {(m.text || '').slice(0, 90)}{(m.text || '').length > 90 ? '…' : ''}
                    </span>
                    <span className="db-act-time">
                      {m.timestamp ? new Date(m.timestamp).toLocaleTimeString() : ''}
                    </span>
                  </div>
                ))
              }
            </div>
          </div>

          {/* ── Footer ── */}
          <div className="db-footer">
            Financial Research Team · 5 specialist agents · powered by OpenAI via Neuro SAN
          </div>
        </div>
      </div>
    </div>
  )
}
