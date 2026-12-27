import { useState } from 'react';
import {
  Sparkles,
  Home,
  Upload,
  LayoutDashboard,
  Briefcase,
  MessageSquare,
  Info,
  Menu,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'analyzer', label: 'Analyzer', icon: Upload },
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'recommendations', label: 'Careers', icon: Briefcase },
  { id: 'chatbot', label: 'Chatbot', icon: MessageSquare },
  { id: 'about', label: 'About', icon: Info },
];

export default function Navbar({
  activePage,
  onNavigate,
  hasAnalysis,
  backendOnline,
  ragReady,
  geminiReady,
}) {
  const [menuOpen, setMenuOpen] = useState(false);

  const handleNav = (id) => {
    onNavigate(id);
    setMenuOpen(false);
  };

  return (
    <header className="navbar no-print">
      <div className="navbar-inner">
        <button
          type="button"
          className="brand-button"
          onClick={() => handleNav('home')}
          aria-label="Go to Home"
        >
          <span className="brand-mark">
            <Sparkles size={18} />
          </span>
          <span className="brand-text">
            <strong>CareerLens AI</strong>
            <small>RAG Resume Analyzer</small>
          </span>
        </button>

        <nav className={`nav-links ${menuOpen ? 'open' : ''}`} aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              className={`nav-link ${activePage === id ? 'active' : ''}`}
              onClick={() => handleNav(id)}
            >
              <Icon size={15} />
              <span>{label}</span>
              {id === 'dashboard' && hasAnalysis && <span className="nav-dot" aria-label="Analysis ready" />}
            </button>
          ))}
        </nav>

        <div className="nav-right">
          <div className="status-dots" title="System status">
            <span
              className={`dot-indicator ${backendOnline ? 'dot-ok' : 'dot-off'}`}
              title={backendOnline ? 'Backend API online' : 'Backend API offline'}
            />
            <span
              className={`dot-indicator ${ragReady ? 'dot-ok' : 'dot-warn'}`}
              title={ragReady ? 'ChromaDB RAG indexed' : 'ChromaDB RAG not indexed'}
            />
            <span
              className={`dot-indicator ${geminiReady ? 'dot-ok' : 'dot-warn'}`}
              title={geminiReady ? 'Gemini API ready' : 'Gemini setup needed'}
            />
          </div>

          <button
            type="button"
            className="mobile-menu-btn"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
    </header>
  );
}
