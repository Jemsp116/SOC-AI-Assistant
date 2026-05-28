import { useState, useRef, useEffect } from 'react'
import { Send, RotateCcw, Shield, User } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

const WELCOME = {
  role: 'bot',
  content: `👋 **Welcome to the SOC AI Assistant!**

I'm your AI-powered security analyst, ready to help you:
- 🔍 **Investigate** security incidents and log anomalies
- 📋 **Query** SOPs, playbooks, and security procedures
- 🚨 **Identify** brute-force attacks, port scans, and web exploits
- 🛡️ **Recommend** remediation and containment steps

First, make sure you've ingested your documents via **"Ingest Docs"** in the sidebar.

**Try asking:**
- *"What IPs are brute-forcing SSH?"*
- *"Summarize the nginx attack patterns found."*
- *"What are the incident response steps for a compromised server?"*`,
  sources: [],
}

export default function ChatBox({ api }) {
  const [messages, setMessages] = useState([WELCOME])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId] = useState(() => `analyst-${Date.now()}`)
  const endRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async () => {
    const q = input.trim()
    if (!q || loading) return

    setMessages(prev => [...prev, { role: 'user', content: q, sources: [] }])
    setInput('')
    setLoading(true)

    try {
      const res = await fetch(`${api}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, session_id: sessionId }),
      })
      const data = await res.json()
      if (res.ok) {
        setMessages(prev => [...prev, {
          role: 'bot',
          content: data.answer,
          sources: data.sources || [],
        }])
      } else {
        setMessages(prev => [...prev, {
          role: 'bot',
          content: `❌ **Error:** ${data.detail || 'Request failed.'}`,
          sources: [],
        }])
      }
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'bot',
        content: '❌ **Cannot reach backend.** Make sure the server is running on port 8000.',
        sources: [],
      }])
    } finally {
      setLoading(false)
    }
  }

  const resetChat = async () => {
    try { await fetch(`${api}/api/chat/reset`, { method: 'POST' }) } catch {}
    setMessages([WELCOME])
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div className="page-header">
        <div>
          <h2><span>💬</span> AI Chat</h2>
          <div className="page-subtitle">RAG-powered cybersecurity assistant · Session: {sessionId.slice(-8)}</div>
        </div>
        <button id="btn-reset-chat" className="btn btn-secondary" onClick={resetChat}>
          <RotateCcw size={14} /> Reset Chat
        </button>
      </div>

      {/* Messages */}
      <div className="page-body chat-container">
        <div className="chat-messages">
          {messages.map((msg, i) => (
            <div key={i} className={`message ${msg.role}`}>
              <div className={`msg-avatar ${msg.role}`}>
                {msg.role === 'bot' ? <Shield size={16} /> : <User size={16} />}
              </div>
              <div className="msg-bubble">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
                {msg.sources?.length > 0 && (
                  <div className="msg-sources">
                    {msg.sources.slice(0, 4).map((s, si) => (
                      <span key={si} className="source-tag" title={s.snippet}>
                        📄 {s.file_name}
                        {s.page !== null && s.page !== undefined ? ` p.${s.page + 1}` : ''}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message bot">
              <div className="msg-avatar bot"><Shield size={16} /></div>
              <div className="msg-bubble">
                <div className="typing-dots">
                  <span /><span /><span />
                </div>
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input */}
        <div className="chat-input-area">
          <div className="chat-input-row">
            <textarea
              id="chat-input"
              ref={textareaRef}
              className="chat-input"
              placeholder="Ask the SOC assistant… (Enter to send, Shift+Enter for newline)"
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              rows={1}
            />
            <button
              id="btn-send-chat"
              className="btn btn-primary btn-icon"
              onClick={sendMessage}
              disabled={loading || !input.trim()}
              title="Send message"
            >
              {loading ? <div className="spinner" /> : <Send size={16} />}
            </button>
          </div>
          <div className="text-xs text-muted mt-2">
            Powered by LangChain + ChromaDB + Gemini 2.0 Flash
          </div>
        </div>
      </div>
    </div>
  )
}
