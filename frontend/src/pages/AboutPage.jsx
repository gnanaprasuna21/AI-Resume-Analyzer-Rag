import { ShieldCheck, Layers, Database, Sparkles, AlertTriangle } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="page-stack">
      <div className="page-title-block">
        <h1>About This Project</h1>
        <p className="muted">
          An AI Engineer portfolio project combining full-stack engineering, deterministic skill
          analytics, Retrieval-Augmented Generation (RAG), and the Google Gemini API.
        </p>
      </div>

      <section className="card">
        <h2><Layers size={18} className="inline-icon" /> Architecture Overview</h2>
        <div className="arch-flow">
          <div className="arch-node">React + Vite Frontend</div>
          <span className="arch-arrow">→</span>
          <div className="arch-node">FastAPI REST API</div>
          <span className="arch-arrow">→</span>
          <div className="arch-node">PyMuPDF / DOCX Extractor</div>
          <span className="arch-arrow">→</span>
          <div className="arch-node">ChromaDB Vector Search</div>
          <span className="arch-arrow">→</span>
          <div className="arch-node">Google Gemini API</div>
        </div>
      </section>

      <section className="grid-two">
        <div className="card">
          <h3><Database size={18} className="inline-icon" /> RAG Pipeline</h3>
          <ol className="ordered-list small-paragraph">
            <li>Load curated career role &amp; roadmap text documents.</li>
            <li>Split into overlapping chunks preserving filename and role metadata.</li>
            <li>Generate normalized embeddings with <code>all-MiniLM-L6-v2</code>.</li>
            <li>Persist vectors safely in ChromaDB with deterministic IDs (no duplicates).</li>
            <li>Retrieve top matching chunks semantically for each resume or question.</li>
            <li>Return grounded answers with explicit source filenames.</li>
          </ol>
        </div>

        <div className="card">
          <h3><Sparkles size={18} className="inline-icon" /> Transparent Scoring</h3>
          <p className="small-paragraph muted">
            Career role rankings use a deterministic formula rather than an opaque AI score:
          </p>
          <div className="formula-box">
            Skill Coverage (%) = (Matched Required Skills / Total Required Skills) × 100
          </div>
          <p className="small-paragraph muted">
            Gemini adds structured insights and personalized learning roadmaps grounded in retrieved
            career documents, clearly separated from facts extracted directly from your resume.
          </p>
        </div>
      </section>

      <section className="card">
        <h3><ShieldCheck size={18} className="inline-icon ok-text" /> Privacy &amp; Security</h3>
        <ul className="plain-list small-paragraph">
          <li>API keys stay exclusively in <code>backend/.env</code> — never in frontend code or Git.</li>
          <li>Uploaded resumes are processed strictly in memory and are never saved permanently or indexed into ChromaDB.</li>
          <li>When Gemini generates insights, email and phone numbers are excluded from the prompt.</li>
          <li>Retrieved knowledge chunks and resume content are delimited as untrusted data to reduce prompt-injection risk.</li>
          <li>CORS restricts API access to the configured frontend origin.</li>
        </ul>
      </section>

      <section className="card">
        <h3><AlertTriangle size={18} className="inline-icon warn-text" /> Current Limitations</h3>
        <ul className="plain-list small-paragraph muted">
          <li>Scanned image-only PDFs are not supported yet (OCR is a planned future enhancement).</li>
          <li>Skill coverage measures requirement overlap only and does not guarantee employment.</li>
          <li>Production hosting requires a persistent disk or managed vector database (e.g., Qdrant Cloud) for ChromaDB data.</li>
        </ul>
      </section>
    </div>
  );
}
