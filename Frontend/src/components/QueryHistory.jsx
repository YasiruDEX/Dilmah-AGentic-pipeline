function QueryHistory({ history, onHistoryClick }) {
  return (
    <div className="queries-card">
      <div className="queries-header">Recent Queries</div>
      <div className="queries-list">
        {history.length === 0 ? (
          <div className="query-item">
            <div className="query-text" style={{ color: '#888' }}>No recent queries</div>
          </div>
        ) : (
          history.map((entry) => (
            <div
              key={entry.id}
              className="query-item"
              onClick={() => onHistoryClick(entry)}
            >
              <div className="query-text">{entry.query}</div>
              <div className={`query-result ${entry.success ? 'success' : 'failed'}`}>
                {entry.success ? 'Completed' : 'Failed'}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default QueryHistory
