import { useState, useCallback } from 'react'
import { Upload, FileText, AlertTriangle, CheckCircle, X } from 'lucide-react'

const LOG_TYPES = [
  { value: 'auto',  label: 'Auto-detect' },
  { value: 'auth',  label: 'auth.log  — SSH / login events' },
  { value: 'ufw',   label: 'ufw.log   — Firewall blocks' },
  { value: 'nginx', label: 'nginx_access.log — Web requests' },
]

export default function LogUpload({ api, onIngested }) {
  const [file, setFile] = useState(null)
  const [logType, setLogType] = useState('auto')
  const [ingestToRag, setIngestToRag] = useState(true)
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleFile = (f) => {
    if (!f) return
    if (!f.name.endsWith('.log') && !f.name.endsWith('.txt')) {
      setError('Only .log or .txt files are accepted.')
      return
    }
    setFile(f)
    setResult(null)
    setError(null)
  }

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    handleFile(e.dataTransfer.files[0])
  }, [])

  const onDragOver = (e) => { e.preventDefault(); setDragging(true) }
  const onDragLeave = () => setDragging(false)

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    setError(null)
    setResult(null)

    const fd = new FormData()
    fd.append('file', file)
    fd.append('log_type', logType)
    fd.append('ingest_to_rag', ingestToRag)

    try {
      const res = await fetch(`${api}/api/logs/upload`, { method: 'POST', body: fd })
      const data = await res.json()
      if (res.ok) {
        setResult(data)
        if (ingestToRag && onIngested) {
          const chunks = parseInt(data.rag_status?.match(/\d+/)?.[0] || 0)
          onIngested(chunks)
        }
      } else {
        setError(data.detail || 'Upload failed.')
      }
    } catch {
      setError('Cannot reach backend. Is the server running?')
    } finally {
      setUploading(false)
    }
  }

  const clear = () => { setFile(null); setResult(null); setError(null) }

  const threats = result?.analysis?.threats || []
  const summary = result?.analysis?.summary || {}

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div className="page-header">
        <div>
          <h2><span>📂</span> Log Upload & Analysis</h2>
          <div className="page-subtitle">Upload log files for instant pattern-based threat detection + RAG ingestion</div>
        </div>
      </div>

      <div className="page-body">
        {/* Drop Zone */}
        <div
          id="log-dropzone"
          className={`dropzone ${dragging ? 'active' : ''}`}
          onDrop={onDrop}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onClick={() => document.getElementById('file-input').click()}
        >
          <input
            id="file-input"
            type="file"
            accept=".log,.txt"
            style={{ display: 'none' }}
            onChange={e => handleFile(e.target.files[0])}
          />
          <span className="dropzone-icon">📤</span>
          {file ? (
            <>
              <h3>📄 {file.name}</h3>
              <p>{(file.size / 1024).toFixed(1)} KB · Ready to analyze</p>
            </>
          ) : (
            <>
              <h3>Drop a log file here or click to browse</h3>
              <p>Supports <code>.log</code> and <code>.txt</code> — auth, UFW, nginx formats</p>
            </>
          )}
        </div>

        {/* Controls */}
        <div className="card mt-4" style={{ display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <div className="form-group" style={{ flex: '1', minWidth: 200, marginBottom: 0 }}>
            <label className="form-label" htmlFor="log-type-select">Log Type</label>
            <select
              id="log-type-select"
              className="form-select"
              value={logType}
              onChange={e => setLogType(e.target.value)}
            >
              {LOG_TYPES.map(t => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <input
              id="ingest-toggle"
              type="checkbox"
              checked={ingestToRag}
              onChange={e => setIngestToRag(e.target.checked)}
              style={{ accentColor: 'var(--clr-primary)', width: 16, height: 16, cursor: 'pointer' }}
            />
            <label htmlFor="ingest-toggle" className="form-label" style={{ marginBottom: 0, cursor: 'pointer' }}>
              Also ingest into ChromaDB
            </label>
          </div>

          <div style={{ display: 'flex', gap: 8 }}>
            <button
              id="btn-upload-log"
              className="btn btn-primary"
              onClick={handleUpload}
              disabled={!file || uploading}
            >
              {uploading
                ? <><div className="spinner" /> Analyzing…</>
                : <><Upload size={14} /> Analyze Log</>
              }
            </button>
            {file && (
              <button id="btn-clear-log" className="btn btn-secondary" onClick={clear}>
                <X size={14} /> Clear
              </button>
            )}
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="alert-banner error mt-4">
            <AlertTriangle size={16} />
            {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="mt-4">
            {/* Status */}
            <div className="alert-banner success mb-4">
              <CheckCircle size={16} />
              <span>
                <strong>{result.file_name}</strong> analyzed as <code>{result.log_type}</code>.
                {ingestToRag && <> RAG: <strong>{result.rag_status}</strong>.</>}
              </span>
            </div>

            {/* Threat Summary */}
            <div className="card mb-4">
              <div className="card-title">
                🚨 Threat Summary
              </div>
              <pre style={{
                fontFamily: 'var(--font-mono)',
                fontSize: '0.82rem',
                color: 'var(--clr-text-secondary)',
                whiteSpace: 'pre-wrap',
                lineHeight: 1.8,
              }}>
                {result.threat_summary}
              </pre>
            </div>

            {/* Stats */}
            {Object.keys(summary).length > 0 && (
              <div className="card mb-4">
                <div className="card-title">📊 Log Statistics</div>
                <div className="summary-grid">
                  {Object.entries(summary).map(([k, v]) => (
                    <div key={k} className="summary-item">
                      <div className="summary-key">{k.replace(/_/g, ' ')}</div>
                      <div className="summary-val">{typeof v === 'number' ? v.toLocaleString() : String(v)}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Threat Detail Cards */}
            {threats.length > 0 && (
              <div className="card">
                <div className="card-title">🔍 Detected Threats ({threats.length})</div>
                <div className="threat-list">
                  {threats.map((t, i) => (
                    <div key={i} className={`threat-item ${t.severity || 'LOW'}`}>
                      <div className="threat-header">
                        <span className={`threat-severity ${t.severity || 'LOW'}`}>{t.severity || 'UNKNOWN'}</span>
                        <span className="threat-type">{t.type}</span>
                        {t.ip && <code style={{ fontSize: '0.75rem', marginLeft: 'auto' }}>{t.ip}</code>}
                      </div>
                      <div className="threat-desc">{t.description}</div>
                      {t.failed_attempts && (
                        <div className="mt-2">
                          <div className="progress-bar">
                            <div className="progress-fill" style={{ width: `${Math.min(100, (t.failed_attempts / 20) * 100)}%` }} />
                          </div>
                          <div className="text-xs text-muted mt-2">{t.failed_attempts} failed attempts</div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
