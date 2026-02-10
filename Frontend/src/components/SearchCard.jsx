function SearchCard({ query, setQuery, onSearch, loading }) {
  return (
    <div className="search-card">
      <h2>Find Item Codes</h2>
      <p>Enter your product specification to search the engineering database</p>
      <form onSubmit={onSearch}>
        <div className="search-input-wrapper">
          <input
            type="text"
            className="search-input"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., bearing from SKF, FESTO valve, MCB 40 amp..."
            disabled={loading}
          />
          <button type="submit" className="search-btn" disabled={loading}>
            {loading ? (
              <span className="loading">
                <span className="spinner"></span>
                Searching...
              </span>
            ) : 'SEARCH'}
          </button>
        </div>
      </form>
    </div>
  )
}

export default SearchCard
