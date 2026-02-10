import { useState } from 'react'
import { AlertTriangle, Edit2, Check, X, ThumbsUp, Zap } from 'lucide-react'

function ResultsTable({ result, query, categories = [], onGenerate }) {
  const [isEditing, setIsEditing] = useState(false)
  const [selectedCat, setSelectedCat] = useState('')

  const handleManualGenerate = () => {
    if (selectedCat) {
      onGenerate(query, selectedCat)
      setIsEditing(false)
    }
  }

  const isFromMemory = result?.source_document === 'Memory Cache' || result?.category === 'memory_cache'
  const [confirmed, setConfirmed] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [confirmError, setConfirmError] = useState(null)
  const [isCorrecting, setIsCorrecting] = useState(false)
  const [manualCode, setManualCode] = useState('')
  const [displayCode, setDisplayCode] = useState(null)

  const handleCorrectionSave = async () => {
    if (!manualCode.trim()) return
    await handleConfirm(manualCode.trim())
    setDisplayCode(manualCode.trim())
    setIsCorrecting(false)
  }

  const handleConfirm = async (codeToConfirm = null) => {
    if (confirming) return // Prevent multiple clicks

    setConfirming(true)
    setConfirmError(null)

    try {
      // Safely extract string values to avoid circular references
      const code = String(codeToConfirm || result?.item_code || '')
      const description = String(query || '')

      if (!code || !description) {
        throw new Error('Missing item code or description')
      }

      const response = await fetch('https://ea4e-2401-dd00-10-20-f2e7-52db-5118-acfa.ngrok-free.app/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          item_code: code,
          description: description,
        }),
      })

      if (!response.ok) {
        throw new Error('Failed to save to memory')
      }

      const data = await response.json()
      if (data.success) {
        setConfirmed(true)
      } else {
        throw new Error('Server returned unsuccessful status')
      }
    } catch (e) {
      console.error('Failed to confirm:', e)
      setConfirmError(String(e.message || 'Unknown error occurred'))
    } finally {
      setConfirming(false)
    }
  }
  const formatCategory = (cat) =>
    cat?.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ') || ''

  if (!result || result.error || result.item_code === 'UNABLE_TO_CLASSIFY') {
    if (result?.item_code === 'UNABLE_TO_CLASSIFY') {
      return (
        <div className="results-section error-section" style={{ borderColor: 'var(--warning)' }}>
          <div className="error-message">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--warning)" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <h3 style={{ color: 'var(--warning)' }}>Category Unknown</h3>
            <p>We couldn't confidently identify the category for this item.</p>
            <p style={{ fontSize: '13px', marginTop: '8px' }}>Please try adding more details (e.g., product type, materials, brand).</p>

            <div style={{ marginTop: '16px', padding: '12px', background: 'var(--bg-secondary)', borderRadius: '8px' }}>
              <p style={{ marginBottom: '8px', fontWeight: '500' }}>Or select category manually:</p>
              <div style={{ display: 'flex', gap: '8px' }}>
                <select
                  className="theme-select"
                  value={selectedCat}
                  onChange={(e) => setSelectedCat(e.target.value)}
                  style={{ flex: 1 }}
                >
                  <option value="">Select Category...</option>
                  {categories.map(cat => (
                    <option key={cat.name} value={cat.name}>
                      {formatCategory(cat.name).toUpperCase()}
                    </option>
                  ))}
                </select>
                <button
                  className="action-button primary"
                  onClick={handleManualGenerate}
                  disabled={!selectedCat}
                >
                  Retry
                </button>
              </div>
            </div>
          </div>
        </div>
      )
    }

    if (result?.error) {
      return (
        <div className="results-section error-section">
          <div className="error-message">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <h3>Error</h3>
            <p>{result.error}</p>
          </div>
        </div>
      )
    }
    return null
  }

  return (
    <>
      <div className="results-section">
        <div className="results-header">
          <h3>Search Results</h3>
          <span>"{query}"</span>
        </div>

        <table className="results-table">
          <thead>
            <tr>
              <th>ITEM CODE</th>
              <th>NAME</th>
              <th>TYPE</th>
              <th>GROUP</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="item-code">
                {isCorrecting ? (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <input
                      value={manualCode}
                      onChange={(e) => setManualCode(e.target.value)}
                      className="theme-input"
                      style={{ padding: '4px 8px', width: '200px' }}
                    />
                    <button className="icon-button success" onClick={handleCorrectionSave} title="Save Correction">
                      <Check size={16} />
                    </button>
                    <button className="icon-button" onClick={() => setIsCorrecting(false)} title="Cancel">
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span>{displayCode || result.item_code}</span>
                    {!confirmed && !isFromMemory && (
                      <button
                        className="icon-button"
                        onClick={() => { setIsCorrecting(true); setManualCode(displayCode || result.item_code); }}
                        title="Wrong Code? Correct it"
                        style={{ opacity: 0.5 }}
                      >
                        <Edit2 size={14} />
                      </button>
                    )}
                  </div>
                )}
              </td>
              <td>{result.item_description}</td>
              <td>SPARE PARTS</td>
              <td>
                {isEditing ? (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <select
                      className="theme-select"
                      value={selectedCat || result.category}
                      onChange={(e) => setSelectedCat(e.target.value)}
                    >
                      {categories.map(cat => (
                        <option key={cat.name} value={cat.name}>{cat.name}</option>
                      ))}
                    </select>
                    <button className="icon-button success" onClick={handleManualGenerate} title="Save">
                      <Check size={16} />
                    </button>
                    <button className="icon-button" onClick={() => setIsEditing(false)} title="Cancel">
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span>ENG.{formatCategory(result.category).toUpperCase()} ITEM</span>
                    <button
                      className="icon-button"
                      onClick={() => { setIsEditing(true); setSelectedCat(result.category); }}
                      title="Change Category"
                      style={{ opacity: 0.5 }}
                    >
                      <Edit2 size={14} />
                    </button>
                  </div>
                )}
              </td>
            </tr>
          </tbody>
        </table>

        <div className="agent-response">
          <h4>Agent Response</h4>
          <p>
            The item code for {query} is <strong>{displayCode || result.item_code}</strong>.
          </p>
          <p>
            Name: {result.item_description}<br />
            Category: SPARE PARTS &gt; ENG.{formatCategory(result.category).toUpperCase()} ITEM
          </p>

          {(result.remarks || (result.missing_info && result.missing_info.length > 0)) && (
            <div className="remarks-section">
              <h5>Remarks &amp; Recommendations</h5>
              {result.remarks && <p>{result.remarks}</p>}

              {result.missing_info && result.missing_info.length > 0 && (
                <div className="missing-info">
                  <p style={{ marginBottom: '8px', fontSize: '12px', color: '#888' }}>
                    Missing criteria that could improve accuracy:
                  </p>
                  {result.missing_info.map((info, idx) => (
                    <span key={idx}>{info}</span>
                  ))}
                </div>
              )}
            </div>
          )}

          <p className="note">
            Please note that the availability and details of the item may change,
            and it's always a good idea to check the current status before making any decisions.
          </p>

          <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {isFromMemory ? (
              <div style={{
                background: 'rgba(16, 185, 129, 0.1)',
                color: 'var(--success)',
                padding: '8px 12px',
                borderRadius: '6px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '13px',
                fontWeight: '500',
                border: '1px solid rgba(16, 185, 129, 0.2)'
              }}>
                <Zap size={16} />
                <span>Instant Result from Memory Cache</span>
              </div>
            ) : confirmed ? (
              <div style={{ color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '6px', fontWeight: '500' }}>
                <Check size={18} />
                <span>Confirmed & Saved to Memory</span>
              </div>
            ) : (
              <button
                className="action-button success"
                onClick={() => handleConfirm()}
                disabled={confirming}
                style={{
                  background: confirming ? 'var(--text-secondary)' : 'var(--success)',
                  color: 'white',
                  border: 'none',
                  padding: '10px 16px',
                  fontSize: '14px',
                  cursor: confirming ? 'not-allowed' : 'pointer',
                  opacity: confirming ? 0.6 : 1
                }}
              >
                {confirming ? (
                  <>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '8px', animation: 'spin 1s linear infinite' }}>
                      <circle cx="12" cy="12" r="10" opacity="0.25" />
                      <path d="M12 2a10 10 0 0 1 10 10" opacity="0.75" />
                    </svg>
                    Saving...
                  </>
                ) : (
                  <>
                    <ThumbsUp size={16} style={{ marginRight: '8px' }} />
                    Confirm Correct & Train Agent
                  </>
                )}
              </button>
            )}

            {confirmError && (
              <div style={{
                background: 'rgba(239, 68, 68, 0.1)',
                color: 'var(--error)',
                padding: '8px 12px',
                borderRadius: '6px',
                fontSize: '13px',
                border: '1px solid rgba(239, 68, 68, 0.2)'
              }}>
                ⚠️ {confirmError} - Please try again
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  )
}

export default ResultsTable
