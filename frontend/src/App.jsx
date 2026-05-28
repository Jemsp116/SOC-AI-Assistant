import { useState, useEffect } from 'react'
import { Shield, MessageSquare, Upload, LayoutDashboard, RefreshCw, BookOpen } from 'lucide-react'
import Dashboard from './components/Dashboard.jsx'
import ChatBox from './components/ChatBox.jsx'
import LogUpload from './components/LogUpload.jsx'

const API = ''   // proxied via vite config → http://localhost:8000

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [vectorCount, setVectorCount] = useState(0)
  const [ingesting, setIngesting] = useState(false)
  const [ingestMsg, setIngestMsg] = useState(null)

  /* ── Check backend health ── */
  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch(`${API}/api/status`)
        if (res.ok) {
          const data = await res.json()
          setBackendStatus('online')
          setVectorCount(data.collection_count || 0)
        } else {
          setBackendStatus('offline')
        }
      } catch {
        setBackendStatus('offline')
      }
    }
    check()
    const id = setInterval(check, 30000)
    return () => clearInterval(id)
  }, [])

  /* ── Ingest documents ── */
  const handleIngest = async () => {
    setIngesting(true)
    setIngestMsg(null)
    try {
      const res = await fetch(`${API}/api/ingest`, { method: 'POST' })
      const data = await res.json()
      if (res.ok) {
        setIngestMsg({ type: 'success', text: data.message })
        setVectorCount(data.collection_count)
      } else {
        setIngestMsg({ type: 'error', text: data.detail || 'Ingestion failed.' })
      }
    } catch (e) {
      setIngestMsg({ type: 'error', text: 'Cannot reach backend. Is it running?' })
    } finally {
      setIngesting(false)
    }
  }

  const nav = [
    { id: 'dashboard', label: 'Dashboard',   Icon: LayoutDashboard },
    { id: 'chat',      label: 'AI Chat',      Icon: MessageSquare },
    { id: 'logs',      label: 'Log Upload',   Icon: Upload },
  ]

  return (
    <div className="app-shell">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <span className="sidebar-logo-icon">🛡️</span>
          <h1>SOC AI Assistant</h1>
          <span>LangChain + RAG</span>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-label">Navigation</div>
          {nav.map(({ id, label, Icon }) => (
            <button
              key={id}
              id={`nav-${id}`}
              className={`nav-btn ${page === id ? 'active' : ''}`}
              onClick={() => setPage(id)}
            >
              <Icon size={16} />
              {label}
            </button>
          ))}

          <div className="nav-label" style={{ marginTop: 12 }}>Actions</div>
          <button
            id="nav-ingest"
            className="nav-btn"
            onClick={handleIngest}
            disabled={ingesting}
          >
            <RefreshCw size={16} className={ingesting ? 'spin-icon' : ''} />
            {ingesting ? 'Ingesting…' : 'Ingest Docs'}
          </button>

          <button
            id="nav-docs"
            className="nav-btn"
            onClick={() => window.open('http://localhost:8000/docs', '_blank')}
          >
            <BookOpen size={16} />
            API Docs
          </button>
        </nav>

        {ingestMsg && (
          <div style={{ padding: '0 12px 12px' }}>
            <div className={`alert-banner ${ingestMsg.type}`}>
              {ingestMsg.type === 'success' ? '✅' : '❌'}
              <span style={{ fontSize: '0.78rem' }}>{ingestMsg.text}</span>
            </div>
          </div>
        )}

        <div className="sidebar-footer">
          <div className="status-badge">
            <div className={`status-dot ${backendStatus !== 'online' ? 'offline' : ''}`} />
            <div>
              <div style={{ color: 'var(--clr-text-secondary)', fontWeight: 500 }}>
                {backendStatus === 'online' ? 'Backend Online' : backendStatus === 'offline' ? 'Backend Offline' : 'Connecting…'}
              </div>
              <div style={{ fontSize: '0.7rem' }}>
                {vectorCount} chunks indexed
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Main ── */}
      <main className="main-content">
        {page === 'dashboard' && (
          <Dashboard
            vectorCount={vectorCount}
            backendStatus={backendStatus}
            onIngest={handleIngest}
            ingesting={ingesting}
          />
        )}
        {page === 'chat' && <ChatBox api={API} />}
        {page === 'logs' && <LogUpload api={API} onIngested={count => setVectorCount(c => c + count)} />}
      </main>
    </div>
  )
}
