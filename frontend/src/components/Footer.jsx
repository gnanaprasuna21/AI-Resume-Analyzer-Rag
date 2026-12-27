import { ShieldCheck } from 'lucide-react';

export default function Footer({ onNavigate }) {
  return (
    <footer className="site-footer no-print">
      <div className="footer-inner">
        <div>
          <strong>CareerLens AI</strong>
          <p className="muted small-paragraph">
            AI-Powered Resume Analyzer &amp; Career Recommendation System using RAG and Google Gemini API.
          </p>
        </div>
        <div className="footer-links">
          <button type="button" className="text-btn" onClick={() => onNavigate('analyzer')}>
            Analyze Resume
          </button>
          <button type="button" className="text-btn" onClick={() => onNavigate('recommendations')}>
            Career Roles
          </button>
          <button type="button" className="text-btn" onClick={() => onNavigate('about')}>
            About &amp; Privacy
          </button>
        </div>
      </div>
      <div className="footer-bottom">
        <span className="muted small-text">
          <ShieldCheck size={13} className="inline-icon" /> Resumes are processed in memory only. Skill coverage scores do not guarantee hiring.
        </span>
      </div>
    </footer>
  );
}
