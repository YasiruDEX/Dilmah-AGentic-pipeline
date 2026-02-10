import { useRef, useEffect } from 'react'

// Helper to clean markdown symbols from chat response
function cleanMarkdown(text) {
  if (!text) return ''
  return text
    .replace(/\*\*(.*?)\*\*/g, '$1')  // Bold **text**
    .replace(/\*(.*?)\*/g, '$1')      // Italic *text*
    .replace(/`([^`]+)`/g, '$1')      // Code `text`
    .replace(/^[\s]*[-*+][\s]+/gm, '• ') // List items
    .replace(/^#+\s*/gm, '')          // Headers
    .trim()
}

function ChatWidget({ 
  messages, 
  input, 
  setInput, 
  onSend, 
  loading, 
  isOpen, 
  onToggle 
}) {
  const chatEndRef = useRef(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className={`chat-floating ${isOpen ? 'open' : ''}`}>
      {!isOpen && (
        <button className="chat-toggle" onClick={() => onToggle(true)}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
          </svg>
        </button>
      )}
      {isOpen && (
        <div className="chat-card">
          <div className="chat-header">
            <span>Ask About Item Codes</span>
            <button className="chat-close" onClick={() => onToggle(false)}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
          <div className="chat-messages">
            {messages.length === 0 && (
              <div className="chat-message assistant">
                Hi! I can help you understand item code formats and categories. How can I help?
              </div>
            )}
            {messages.map((msg, idx) => (
              <div key={idx} className={`chat-message ${msg.role}`}>
                {msg.role === 'assistant' ? cleanMarkdown(msg.content) : msg.content}
              </div>
            ))}
            {loading && (
              <div className="chat-message assistant">
                <span className="spinner" style={{ borderColor: 'rgba(0,0,0,0.1)', borderTopColor: '#006B6B' }}></span>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
          <div className="chat-input-wrapper">
            <input
              type="text"
              className="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && onSend()}
              placeholder="Ask a question..."
              disabled={loading}
            />
            <button
              className="chat-send"
              onClick={onSend}
              disabled={loading}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="22" y1="2" x2="11" y2="13" />
                <polygon points="22 2 15 22 11 13 2 9 22 2" />
              </svg>
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default ChatWidget
