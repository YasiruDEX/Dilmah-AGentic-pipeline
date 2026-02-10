import { Sun, Moon } from 'lucide-react';

function Header({ theme, toggleTheme }) {
  return (
    <header className="header">
      <div className="header__brand">
        <img src="/logo.png" alt="Dilmah" className="header__logo" />
        <div className="header__text">
          <h1>
            Item Code Lookup
            <span className="version-badge">v3.0</span>
          </h1>
          <p>Engineering Inventory System</p>
        </div>
      </div>
      <nav className="header__nav" style={{ display: 'flex', alignItems: 'center' }}>
        <a href="#" className="active">SEARCH</a>
        <a href="#">CATEGORIES</a>
        <a href="#">HELP</a>

        <button onClick={toggleTheme} className="theme-toggle" aria-label="Toggle theme">
          {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
        </button>
      </nav>
    </header>
  )
}

export default Header
