import { useMemo } from 'react'

function renderMarkdown(text) {
  const lines = text.split('\n')
  const elements = []
  let i = 0
  let inPre = false
  let preLines = []

  while (i < lines.length) {
    const line = lines[i]

    // Code block fence
    if (line.startsWith('```')) {
      if (!inPre) {
        inPre = true
        preLines = []
      } else {
        elements.push(<pre key={`pre-${i}`}>{preLines.join('\n')}</pre>)
        inPre = false
        preLines = []
      }
      i++
      continue
    }
    if (inPre) {
      preLines.push(line)
      i++
      continue
    }

    if (line.startsWith('### ')) {
      elements.push(<h3 key={i}>{inlineRender(line.slice(4))}</h3>)
    } else if (line.startsWith('> ')) {
      elements.push(
        <blockquote key={i} className="md-quote">
          {inlineRender(line.slice(2))}
        </blockquote>
      )
    } else if (line.startsWith('- ') || line.startsWith('* ')) {
      // Collect consecutive list items
      const listItems = []
      while (i < lines.length && (lines[i].startsWith('- ') || lines[i].startsWith('* '))) {
        listItems.push(<li key={i}>{inlineRender(lines[i].slice(2))}</li>)
        i++
      }
      elements.push(<ul key={`ul-${i}`}>{listItems}</ul>)
      continue
    } else if (line === '') {
      elements.push(<div key={i} className="md-spacer" />)
    } else {
      elements.push(<p key={i}>{inlineRender(line)}</p>)
    }
    i++
  }
  return elements
}

function inlineRender(text) {
  const parts = []
  const regex = /(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)/g
  let last = 0
  let m

  while ((m = regex.exec(text)) !== null) {
    if (m.index > last) parts.push(text.slice(last, m.index))
    if (m[2]) parts.push(<strong key={m.index}>{m[2]}</strong>)
    else if (m[3]) parts.push(<em key={m.index}>{m[3]}</em>)
    else if (m[4]) parts.push(<code key={m.index} className="md-code">{m[4]}</code>)
    last = m.index + m[0].length
  }
  if (last < text.length) parts.push(text.slice(last))
  return parts
}

export default function Message({ message }) {
  const { role, text, timestamp } = message
  const isUser  = role === 'user'
  const isError = role === 'error'

  const timeStr = useMemo(() =>
    timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    [timestamp]
  )

  return (
    <div className={`message-row ${isUser ? 'user' : 'assistant'} ${isError ? 'error' : ''}`}>
      {!isUser && <div className="avatar">{isError ? '⚠️' : '📊'}</div>}
      <div className="bubble-wrap">
        <div className="bubble">
          {renderMarkdown(text)}
        </div>
        <div className="msg-time">{timeStr}</div>
      </div>
      {isUser && <div className="avatar user-avatar">👤</div>}
    </div>
  )
}
