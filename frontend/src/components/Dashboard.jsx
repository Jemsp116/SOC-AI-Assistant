import { useState, useEffect } from 'react'
import { RefreshCw, Database, Cpu, Server, ShieldAlert, Activity } from 'lucide-react'

const QUICK_QUERIES = [
  'What IPs are brute-forcing SSH?',
  'Summarize the nginx attack patterns.',
  'What ports are being scanned?',
  'List all successful logins.',
  'What are the incident response steps for a compromised server?',
]

export default function Dashboard({ vectorCount, backendStatus, onIngest, ingesting }) {
  const [vsStats, setVsStats] = useState(null)
  const [loadingStats, setLoadingStats] = useState(false)

  const fetchStats = async () => {
    setLoadingStats(true)
    try {
      const res = await fetch('/api/vectorstore/stats')
      if (res.ok) setVsStats(await res.json())
    } catch {}
    setLoadingStats(false)
  }

  useEffect(() => { fetchStats() }, [])

  const statCards = [
    {
      label: 'Vector Chunks',
      value: vectorCount.toLocaleString(),
      sub: 'Documents indexed in ChromaDB',
      Icon: Database,
      accent: 'var(--clr-primary)',
    },
    {
      label: 'Backend Status',
      value: backendStatus === 'online' ? 'Online' : backendStatus === 'offline' ? 'Offline' : '…',
      sub: 'FastAPI + LangChain server',
      Icon: Server,
      accent: backendStatus === 'online' ? 'var(--clr-accent-green)' : 'var(--clr-high)',
    },
    {
      label: 'AI Model',
      value: 'Gemini 2.0',
      sub: 'Google Gemini 2.0 Flash',
      Icon: Cpu,
      accent: 'var(--clr-secondary)',
    },
    {
      label: 'Embeddings',
      value: 'Emb-004',
      sub: 'models/text-embedding-004',
      Icon: Activity,
      accent: 'var(--clr-accent-orange)',
    },
  ]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div className="page-header">
        <div>
          <h2><span>📊</span> Dashboard</h2>
          <div className="page-subtitle">System overview — Security Operations Center AI Assistant</div>
        </div>
        <button
          id="btn-dashboard-ingest"
          className="btn btn-primary"
          onClick={onIngest}
          disabled={ingesting || backendStatus !== 'online'}
        >
          {ingesting
            ? <><div className="spinner" /> Ingesting…</>
            : <><RefreshCw size={14} /> Ingest Documents</>
          }
        </button>
      </div>

      <div className="page-body">
        {/* Stat Cards */}
        <div className="stats-grid">
          {statCards.map(({ label, value, sub, Icon, accent }) => (
            <div key={label} className="stat-card" style={{ '--accent': accent }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div className="stat-label">{label}</div>
                  <div className="stat-value" style={{ color: accent }}>{value}</div>
                  <div className="stat-sub">{sub}</div>
                </div>
                <div style={{
                  width: 40, height: 40, borderRadius: '50%',
                  background: `color-mix(in srgb, ${accent} 15%, transparent)`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  color: accent, flexShrink: 0,
                }}>
                  <Icon size={18} />
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Architecture + Quick Queries row */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          {/* Quick Queries */}
          <div className="card">
            <div className="card-title">
              <ShieldAlert size={14} /> Quick Query Suggestions
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {QUICK_QUERIES.map((q, i) => (
                <div
                  key={i}
                  style={{
                    padding: '10px 14px',
                    background: 'var(--clr-bg-elevated)',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--clr-border)',
                    fontSize: '0.85rem',
                    color: 'var(--clr-text-secondary)',
                    cursor: 'default',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                  }}
                >
                  <span style={{ color: 'var(--clr-primary)', fontSize: '0.7rem' }}>›</span>
                  {q}
                </div>
              ))}
            </div>
          </div>

          {/* RAG Architecture */}
          <div className="card">
            <div className="card-title">
              <Activity size={14} /> RAG Pipeline
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {[
                { step: '1', label: 'Document Ingestion', detail: 'PDF loader + TextLoader', color: 'var(--clr-primary)' },
                { step: '2', label: 'Text Splitting', detail: 'Chunk size 1000 (PDFs) / 500 (logs)', color: 'var(--clr-secondary)' },
                { step: '3', label: 'Embeddings', detail: 'text-embedding-3-small → vectors', color: 'var(--clr-accent-green)' },
                { step: '4', label: 'ChromaDB Storage', detail: 'Persistent vector store', color: 'var(--clr-accent-orange)' },
                { step: '5', label: 'MMR Retrieval', detail: 'Top-6 diverse chunks', color: 'var(--clr-accent-yellow)' },
                { step: '6', label: 'LLM Generation', detail: 'Gemini 2.0 Flash + SOC system prompt', color: 'var(--clr-high)' },
              ].map(({ step, label, detail, color }) => (
                <div key={step} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <div style={{
                    width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
                    background: `color-mix(in srgb, ${color} 20%, transparent)`,
                    border: `1px solid color-mix(in srgb, ${color} 40%, transparent)`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: '0.7rem', fontWeight: 700, color,
                  }}>
                    {step}
                  </div>
                  <div>
                    <div style={{ fontSize: '0.85rem', fontWeight: 500, color: 'var(--clr-text-primary)' }}>{label}</div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--clr-text-muted)', fontFamily: 'var(--font-mono)' }}>{detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Backend Status Detail */}
        {backendStatus !== 'online' && (
          <div className="alert-banner error mt-4">
            <ShieldAlert size={16} />
            <div>
              <strong>Backend is offline.</strong> Start it with:
              <code style={{ display: 'block', marginTop: 4 }}>
                cd SOC-AI-Assistant/backend && python app.py
              </code>
            </div>
          </div>
        )}

        {vectorCount === 0 && backendStatus === 'online' && (
          <div className="alert-banner info mt-4">
            <Database size={16} />
            <div>
              Vector store is empty. Click <strong>Ingest Documents</strong> to load the sample logs into ChromaDB before chatting.
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
