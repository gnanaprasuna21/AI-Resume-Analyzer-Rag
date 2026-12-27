import { useState } from 'react';
import {
  Send,
  Loader2,
  Database,
  Sparkles,
  BookOpen,
  Trash2,
  ShieldCheck,
} from 'lucide-react';
import { askCareerQuestion, extractApiError } from '../services/api.js';

const EXAMPLE_QUESTIONS = [
  'Which job role matches my skills?',
  'What skills am I missing for a Data Scientist role?',
  'How can I become an AI Engineer?',
  'What is the difference between Data Analyst and Data Scientist?',
  'How can I improve my resume?',
  'Which Python topics should I learn?',
];

function getModeBadge(mode) {
  switch (mode) {
    case 'rag_gemini':
      return { label: 'RAG + Gemini', className: 'badge-rag-ok', Icon: Sparkles };
    case 'rag_chromadb':
      return { label: 'RAG (ChromaDB)', className: 'badge-rag-ok', Icon: Database };
    case 'rag_insufficient_context':
      return { label: 'Insufficient Context', className: 'badge-rag-pending', Icon: BookOpen };
    case 'catalog_fallback':
      return { label: 'Catalog Fallback', className: 'badge-rag-pending', Icon: BookOpen };
    default:
      return { label: 'Assistant', className: '', Icon: BookOpen };
  }
}

export default function ChatbotPage({ result, ragReady, geminiReady, onNavigate }) {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      mode: ragReady && geminiReady ? 'rag_gemini' : ragReady ? 'rag_chromadb' : 'catalog_fallback',
      text: 'Hi! Ask me anything about career roles, missing skills, Python/AI learning roadmaps, or improving your resume. I answer using retrieved documents from ChromaDB and cite my sources.',
      sources: [],
      sourceDetails: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const extractedSkills = result?.parsed_resume?.skills || [];
  const resumeContext = result?.parsed_resume
    ? [
        result.parsed_resume.education?.join('; '),
        result.parsed_resume.experience?.slice(0, 3).join('; '),
        result.parsed_resume.projects?.slice(0, 2).join('; '),
      ]
        .filter(Boolean)
        .join(' | ')
    : '';

  const sendMessage = async (event, presetText = null) => {
    if (event) event.preventDefault();
    const text = (presetText ?? input).trim();
    if (text.length < 3) {
      setError('Please enter at least 3 characters.');
      return;
    }

    const userMsg = { id: `u-${Date.now()}`, role: 'user', text };
    setMessages((prev) => [...prev, userMsg]);
    if (!presetText) setInput('');
    setError('');
    setLoading(true);

    try {
      const data = await askCareerQuestion(text, extractedSkills, null, resumeContext || null, 4);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          mode: data.mode,
          text: data.answer,
          sources: data.sources || [],
          sourceDetails: data.source_details || [],
        },
      ]);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleClear = () => {
    setMessages((prev) => prev.slice(0, 1));
    setError('');
  };

  return (
    <div className="page-stack">
      <div className="dashboard-header">
        <div>
          <h1>AI Career Chatbot</h1>
          <p className="muted small-paragraph">
            Grounded in ChromaDB career documents
            {geminiReady ? ' + Google Gemini synthesis.' : ' (configure GEMINI_MODEL for Gemini synthesis).'}
          </p>
        </div>
        <div className="header-actions">
          <span className={`badge ${ragReady && geminiReady ? 'badge-rag-ok' : 'badge-rag-pending'}`}>
            {ragReady && geminiReady ? 'RAG + Gemini Active' : ragReady ? 'RAG Active' : 'Catalog Fallback'}
          </span>
          <button type="button" className="secondary-btn" onClick={handleClear}>
            <Trash2 size={14} /> Clear Chat
          </button>
        </div>
      </div>

      <div className="context-strip">
        <ShieldCheck size={15} className="ok-text" />
        {extractedSkills.length > 0 ? (
          <span>
            Resume context attached (<strong>{extractedSkills.length}</strong> extracted skills from your current session only).
          </span>
        ) : (
          <span>
            No resume attached yet.{' '}
            <button type="button" className="text-btn" onClick={() => onNavigate('analyzer')}>
              Upload a resume
            </button>{' '}
            for personalized skill-gap answers.
          </span>
        )}
      </div>

      <section className="card chat-shell">
        <div className="example-row">
          {EXAMPLE_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              className="example-chip"
              disabled={loading}
              onClick={() => sendMessage(null, q)}
            >
              {q}
            </button>
          ))}
        </div>

        <div className="chat-thread" aria-live="polite">
          {messages.map((msg) => {
            if (msg.role === 'user') {
              return (
                <div key={msg.id} className="bubble bubble-user">
                  <p>{msg.text}</p>
                </div>
              );
            }
            const meta = getModeBadge(msg.mode);
            const BadgeIcon = meta.Icon;
            return (
              <div key={msg.id} className="bubble bubble-assistant">
                <div className="answer-meta-bar">
                  <span className={`badge ${meta.className}`}>
                    <BadgeIcon size={12} className="inline-icon" /> {meta.label}
                  </span>
                </div>
                <pre className="bubble-text">{msg.text}</pre>

                {msg.sources?.length > 0 && (
                  <div className="sources-box">
                    <strong>Sources:</strong>{' '}
                    {msg.sources.map((src) => (
                      <span key={src} className="chip chip-source">{src}</span>
                    ))}
                  </div>
                )}

                {msg.sourceDetails?.length > 0 && (
                  <details className="excerpt-details">
                    <summary>Inspect retrieved excerpts ({msg.sourceDetails.length})</summary>
                    <div className="excerpt-list">
                      {msg.sourceDetails.map((d) => (
                        <div key={`${d.source}-${d.chunk_index}`} className="excerpt-item">
                          <div className="excerpt-header">
                            <strong>{d.title}</strong> (<code>{d.source}</code>, chunk {d.chunk_index})
                            <span className="score-mini">{(d.similarity_score * 100).toFixed(1)}%</span>
                          </div>
                          <p className="muted small-paragraph">{d.excerpt}</p>
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            );
          })}

          {loading && (
            <div className="bubble bubble-assistant loading-bubble">
              <Loader2 size={16} className="spin" /> Retrieving context &amp; generating response...
            </div>
          )}
        </div>

        {error && <p className="error-text">{error}</p>}

        <form className="chat-form" onSubmit={sendMessage}>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about roles, skills, roadmaps, or resume improvements..."
            aria-label="Chat message"
            disabled={loading}
          />
          <button type="submit" className="primary-btn" disabled={loading || input.trim().length < 3}>
            {loading ? <Loader2 size={16} className="spin" /> : <Send size={16} />}
            Send
          </button>
        </form>
      </section>
    </div>
  );
}
