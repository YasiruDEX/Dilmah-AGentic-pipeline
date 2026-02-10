import { useState, useEffect } from 'react'
import './App.css'
import Header from './components/Header'
import SearchCard from './components/SearchCard'
import ResultsTable from './components/ResultsTable'
import ThinkingSteps from './components/ThinkingSteps'
import QueryHistory from './components/QueryHistory'
import ChatWidget from './components/ChatWidget'
import Footer from './components/Footer'
import KnowledgeSourceCard from './components/KnowledgeSourceCard'

const API_URL = 'https://ea4e-2401-dd00-10-20-f2e7-52db-5118-acfa.ngrok-free.app'

// LocalStorage keys
const HISTORY_KEY = 'dilmah_query_history'
const CHAT_KEY = 'dilmah_chat_history'

function App() {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [queryHistory, setQueryHistory] = useState([])
  const [categories, setCategories] = useState([]) // New state
  const [verificationData, setVerificationData] = useState(null) // For interstitial

  const [chatMessages, setChatMessages] = useState([])
  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [chatOpen, setChatOpen] = useState(false)

  // Theme State
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light')

  // Apply theme
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('theme', theme)
  }, [theme])

  const toggleTheme = () => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light')
  }

  // Load history from localStorage
  useEffect(() => {
    const savedHistory = localStorage.getItem(HISTORY_KEY)
    if (savedHistory) {
      try {
        setQueryHistory(JSON.parse(savedHistory))
      } catch (e) {
        console.error('Failed to load history:', e)
      }
    }

    const savedChat = localStorage.getItem(CHAT_KEY)
    if (savedChat) {
      try {
        setChatMessages(JSON.parse(savedChat))
      } catch (e) {
        console.error('Failed to load chat:', e)
      }
    }
  }, [])

  // Load categories
  useEffect(() => {
    fetch(`${API_URL}/categories`)
      .then(res => res.json())
      .then(data => setCategories(data))
      .catch(err => console.error('Failed to load categories:', err))
  }, [])

  // Save history to localStorage
  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(queryHistory))
  }, [queryHistory])

  // Save chat to localStorage
  useEffect(() => {
    localStorage.setItem(CHAT_KEY, JSON.stringify(chatMessages))
  }, [chatMessages])

  const generateCode = async (description, category = null, skipVerification = false) => {
    if (!description || loading) return

    setLoading(true)
    setResult(null)
    setVerificationData(null)

    try {
      // 1. Verification Step (unless skipped or manual category provided)
      if (!skipVerification && !category) {
        const classResponse = await fetch(`${API_URL}/classify`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ description }),
        })
        const classData = await classResponse.json()

        // Memory Match Check
        if (classData.category === 'memory_cache' || classData.item_code) {
          // It's a memory match! Proceed to result directly (simulate success struct)
          setResult({
            item_code: classData.item_code,
            item_description: description, // Should use from memory if available?
            category: 'memory_cache',
            source_document: 'Memory Cache',
            confidence: 1.0,
            remarks: 'Directly retrieved from memory cache.'
          })
          // Add to history
          addToHistory(description, classData.item_code)
          setLoading(false)
          return
        }

        // Show Verification UI
        setVerificationData({ ...classData, query: description })
        setLoading(false)
        return
      }

      const payload = { description }
      if (category) payload.category = category

      const response = await fetch(`${API_URL}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        throw new Error('Failed to generate item code')
      }

      const data = await response.json()
      setResult(data)
      addToHistory(description, data.item_code)

    } catch (err) {
      setResult({ error: err.message })
    } finally {
      // Always clear loading at the end of this request cycle.
      // Using `verificationData` here can read a stale value from the render
      // where this function was created (e.g., confirm flow), leaving loading stuck.
      setLoading(false)
    }
  }

  const addToHistory = (query, itemCode) => {
    const newEntry = {
      id: Date.now(),
      query: query,
      itemCode: itemCode,
      success: itemCode && itemCode !== 'ERROR' && itemCode !== 'GENERATION_FAILED',
      timestamp: new Date().toISOString(),
    }
    setQueryHistory(prev => [newEntry, ...prev.slice(0, 19)])
  }


  const handleSearch = (e) => {
    e?.preventDefault()
    if (!query.trim()) return
    generateCode(query.trim())
  }

  const handleHistoryClick = (entry) => {
    setQuery(entry.query)
  }

  const handleChatSend = async () => {
    if (!chatInput.trim() || chatLoading) return

    const userMessage = { role: 'user', content: chatInput.trim() }
    setChatMessages(prev => [...prev, userMessage])
    setChatInput('')
    setChatLoading(true)

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: chatInput.trim(),
          history: chatMessages.slice(-10),
        }),
      })

      const data = await response.json()
      setChatMessages(prev => [...prev, { role: 'assistant', content: data.response }])
    } catch (err) {
      setChatMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.'
      }])
    } finally {
      setChatLoading(false)
    }
  }

  return (
    <div className="app">
      <Header theme={theme} toggleTheme={toggleTheme} />

      <main className="main">
        <div className="content">
          <SearchCard
            query={query}
            setQuery={setQuery}
            onSearch={handleSearch}
            loading={loading}
          />

          {verificationData ? (
            <div className="results-section" style={{ marginTop: '20px' }}>
              <div className="results-header" style={{ background: 'linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%)', color: 'white', padding: '16px 20px' }}>
                <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                    <line x1="12" y1="9" x2="12" y2="13" />
                    <line x1="12" y1="17" x2="12.01" y2="17" />
                  </svg>
                  <span>Category Verification Required</span>
                </h3>
              </div>

              <div className="agent-response">
                <p style={{ fontSize: '14px', marginBottom: '20px' }}>
                  Based on your query "<strong>{verificationData.query}</strong>", the AI detected:
                </p>

                <div style={{
                  margin: '24px 0',
                  padding: '20px',
                  background: 'linear-gradient(135deg, rgba(var(--primary-rgb), 0.1) 0%, rgba(var(--primary-rgb), 0.05) 100%)',
                  border: '2px solid var(--primary)',
                  borderRadius: '12px',
                  fontSize: '20px',
                  fontWeight: '600',
                  textAlign: 'center',
                  letterSpacing: '0.5px'
                }}>
                  {verificationData.category.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                </div>

                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '24px', textAlign: 'center' }}>
                  Please confirm this is correct, or select a different category below.
                </p>

                <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
                  <button
                    className="action-button primary"
                    onClick={() => generateCode(verificationData.query, verificationData.category, true)}
                    style={{ minWidth: '140px', fontSize: '14px', fontWeight: '500' }}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" style={{ marginRight: '6px' }}>
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                    Confirm & Proceed
                  </button>

                  <select
                    className="theme-select"
                    onChange={(e) => {
                      if (e.target.value) generateCode(verificationData.query, e.target.value, true)
                    }}
                    defaultValue=""
                    style={{ minWidth: '200px', padding: '10px 16px', fontSize: '14px' }}
                  >
                    <option value="" disabled>Or Change Category...</option>
                    {categories.map(cat => (
                      <option key={cat.name} value={cat.name}>
                        {cat.name.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          ) : (
            <ResultsTable
              result={result}
              query={query}
              categories={categories}
              onGenerate={generateCode}
            />
          )}


          <ThinkingSteps steps={result?.thinking_steps} />

          <KnowledgeSourceCard
            sourceDocument={result?.source_document}
            retrievedContext={result?.retrieved_context}
          />
        </div>

        <div className="sidebar">
          <QueryHistory
            history={queryHistory}
            onHistoryClick={handleHistoryClick}
          />

          <ChatWidget
            messages={chatMessages}
            input={chatInput}
            setInput={setChatInput}
            onSend={handleChatSend}
            loading={chatLoading}
            isOpen={chatOpen}
            onToggle={setChatOpen}
          />
        </div>
      </main>

      <Footer />
    </div>
  )
}

export default App
