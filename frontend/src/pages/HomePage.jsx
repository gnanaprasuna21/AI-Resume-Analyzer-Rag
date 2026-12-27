import {
  ArrowRight,
  FileSearch,
  Database,
  Sparkles,
  Target,
  Map,
  MessageSquare,
  Activity,
  Upload,
} from 'lucide-react';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Smart Resume Parsing',
    description: 'Extracts contact details, education, experience, projects, certifications, and categorized skills from PDF or DOCX resumes in memory.',
  },
  {
    icon: Target,
    title: 'Transparent Skill Matching',
    description: 'Scores 7 tech and AI career roles using a clear deterministic skill coverage percentage — never hidden black-box predictions.',
  },
  {
    icon: Database,
    title: 'ChromaDB RAG Retrieval',
    description: 'Searches a persistent career knowledge base using Sentence Transformers (all-MiniLM-L6-v2) embeddings and cosine similarity.',
  },
  {
    icon: Sparkles,
    title: 'Google Gemini AI Insights',
    description: 'Combines extracted facts with retrieved role requirements via the official google-genai SDK for structured, grounded feedback.',
  },
  {
    icon: Map,
    title: 'Personalized Learning Roadmap',
    description: 'Turns missing skills into a step-by-step Beginner, Intermediate, and Advanced roadmap with recommended tools and project ideas.',
  },
  {
    icon: MessageSquare,
    title: 'Grounded Career Chatbot',
    description: 'Answers role comparisons, skill-gap questions, and interview prep prompts with cited source filenames and context excerpts.',
  },
];

const STEPS = [
  { num: '01', title: 'Upload Resume', desc: 'Select a text-based PDF or DOCX file (processed in memory, never saved permanently).' },
  { num: '02', title: 'Extract & Score', desc: 'Parse skills and sections cleanly, then compute transparent role skill coverage percentages.' },
  { num: '03', title: 'Retrieve Knowledge', desc: 'Query ChromaDB semantically for matching job descriptions, responsibilities, and roadmaps.' },
  { num: '04', title: 'Gemini Guidance', desc: 'Generate structured insights, personalized roadmaps, and cited chatbot responses.' },
];

const TECH_STACK = [
  'React 18',
  'Vite',
  'Axios',
  'Lucide React',
  'FastAPI',
  'Pydantic v2',
  'PyMuPDF',
  'Sentence Transformers',
  'ChromaDB',
  'Google Gemini API',
  'Pytest',
];

export default function HomePage({ onNavigate, health, ragStatus, geminiStatus }) {
  return (
    <div className="page-stack">
      <section className="hero-banner">
        <div className="hero-eyebrow">
          <Sparkles size={14} /> RAG + Google Gemini Career Platform
        </div>
        <h1>Turn Your Resume Into a Clear AI Career Roadmap</h1>
        <p className="hero-subtitle">
          Upload a PDF or DOCX resume to uncover skill coverage gaps, compare career roles, retrieve
          grounded knowledge with ChromaDB, and get structured guidance powered by Google Gemini.
        </p>
        <div className="hero-actions">
          <button type="button" className="primary-btn btn-lg" onClick={() => onNavigate('analyzer')}>
            <Upload size={18} /> Get Started <ArrowRight size={17} />
          </button>
          <button type="button" className="secondary-btn btn-lg" onClick={() => onNavigate('chatbot')}>
            <MessageSquare size={17} /> Try Career Chatbot
          </button>
        </div>

        <div className="hero-status-row">
          <span className={`status-pill ${health ? 'status-ok' : 'status-bad'}`}>
            <Activity size={13} /> {health ? `API Online (v${health.version})` : 'API Offline'}
          </span>
          <span className={`status-pill ${ragStatus?.rag_ready ? 'status-ok' : 'status-warn'}`}>
            <Database size={13} />{' '}
            {ragStatus?.rag_ready
              ? `RAG Ready (${ragStatus.indexed_chunk_count} chunks)`
              : 'RAG Indexing Needed'}
          </span>
          <span className={`status-pill ${geminiStatus?.gemini_ready ? 'status-ok' : 'status-warn'}`}>
            <Sparkles size={13} />{' '}
            {geminiStatus?.gemini_ready ? 'Gemini Ready' : 'Gemini Setup Needed'}
          </span>
        </div>
      </section>

      <section className="landing-section">
        <div className="section-heading">
          <h2>Key Features</h2>
          <p className="muted">Built to combine deterministic clarity with modern Retrieval-Augmented Generation.</p>
        </div>
        <div className="features-grid">
          {FEATURES.map(({ icon: Icon, title, description }) => (
            <article key={title} className="feature-card">
              <span className="feature-icon"><Icon size={20} /></span>
              <h3>{title}</h3>
              <p className="muted small-paragraph">{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="landing-section">
        <div className="section-heading">
          <h2>How It Works</h2>
          <p className="muted">Four transparent stages from resume upload to actionable career advice.</p>
        </div>
        <div className="steps-grid">
          {STEPS.map((step) => (
            <div key={step.num} className="step-card">
              <span className="step-num">{step.num}</span>
              <h3>{step.title}</h3>
              <p className="muted small-paragraph">{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="card tech-section">
        <div className="section-heading">
          <h2>Technology Stack</h2>
          <p className="muted">Modern full-stack Python, vector search, and generative AI architecture.</p>
        </div>
        <div className="tech-pills">
          {TECH_STACK.map((tech) => (
            <span key={tech} className="tech-pill">{tech}</span>
          ))}
        </div>
      </section>
    </div>
  );
}
