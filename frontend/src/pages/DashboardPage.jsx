import {
  Printer,
  Download,
  Upload,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  Database,
  ShieldCheck,
  MessageSquare,
  Map,
  Briefcase,
  GraduationCap,
  FolderGit2,
} from 'lucide-react';
import SkillCoverageChart from '../components/SkillCoverageChart.jsx';
import RoadmapView from '../components/RoadmapView.jsx';

export default function DashboardPage({ result, onNavigate }) {
  if (!result) {
    return (
      <div className="card empty-state">
        <Upload size={36} className="muted" />
        <h2>No Resume Analyzed Yet</h2>
        <p className="muted">
          Upload a PDF or DOCX resume to unlock your dashboard, skill coverage chart, Gemini AI
          insights, and personalized learning roadmap.
        </p>
        <button type="button" className="primary-btn" onClick={() => onNavigate('analyzer')}>
          Go to Resume Analyzer
        </button>
      </div>
    );
  }

  const {
    filename,
    file_type: fileType,
    extracted_char_count: charCount,
    parsed_resume: parsed,
    analysis,
    recommendations = [],
    rag_matches: ragMatches = [],
    rag_sources: ragSources = [],
    rag_retrieval_used: ragUsed = false,
    ai_insights: aiInsights = null,
    ai_learning_roadmap: aiRoadmap = null,
    ai_status: aiStatus = 'not_configured',
    ai_message: aiMessage = '',
    privacy_notice: privacyNotice,
    analysis_mode: analysisMode,
  } = result;

  const topRole = recommendations[0] || null;

  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `resume-analysis-${filename.replace(/\.[^.]+$/, '')}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handlePrintPdf = () => {
    window.print();
  };

  return (
    <div className="page-stack print-report">
      <div className="dashboard-header">
        <div>
          <h1>Analysis Dashboard</h1>
          <p className="muted small-paragraph">
            File: <strong>{filename}</strong> ({fileType.toUpperCase()} · {charCount} chars) · Mode: <code>{analysisMode}</code>
          </p>
        </div>
        <div className="header-actions no-print">
          <button type="button" className="secondary-btn" onClick={handleDownloadJson}>
            <Download size={15} /> Export JSON
          </button>
          <button type="button" className="primary-btn" onClick={handlePrintPdf}>
            <Printer size={15} /> Download PDF Report
          </button>
        </div>
      </div>

      <section className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Skills Extracted</span>
          <strong className="kpi-value">{parsed.skills.length}</strong>
          <span className="muted small-text">{Object.keys(parsed.categorized_skills).length} categories</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Top Role Coverage</span>
          <strong className="kpi-value">
            {topRole ? `${topRole.skill_coverage_percent.toFixed(1)}%` : '—'}
          </strong>
          <span className="muted small-text">{topRole ? topRole.role_name : 'No match yet'}</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">RAG Retrieval</span>
          <strong className="kpi-value">{ragUsed ? `${ragMatches.length} Matches` : 'Off'}</strong>
          <span className="muted small-text">{ragUsed ? 'ChromaDB vector search' : 'Index KB to enable'}</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Gemini AI Insights</span>
          <strong className="kpi-value">
            {aiStatus === 'generated' ? 'Ready' : aiStatus === 'error_fallback' ? 'Fallback' : 'Pending'}
          </strong>
          <span className="muted small-text">google-genai SDK</span>
        </div>
      </section>

      <section className="card">
        <div className="section-header">
          <h2>Resume Summary</h2>
          <span className="badge">Extracted Facts vs. Suggestions</span>
        </div>
        <p>{analysis.summary}</p>
        <p className="privacy-line">
          <ShieldCheck size={15} /> {privacyNotice}
        </p>
      </section>

      <section className="card grid-two">
        <div>
          <h3>Extracted Profile Facts</h3>
          <dl className="facts-list">
            <div><dt>Name</dt><dd>{parsed.candidate_name || 'Not detected'}</dd></div>
            <div><dt>Email</dt><dd>{parsed.email || 'Not detected'}</dd></div>
            <div><dt>Phone</dt><dd>{parsed.phone || 'Not detected'}</dd></div>
          </dl>
        </div>
        <div>
          <h3>Detected Sections</h3>
          <ul className="icon-list">
            <li><GraduationCap size={16} /> Education items: {parsed.education.length}</li>
            <li><Briefcase size={16} /> Experience / Internships: {parsed.experience.length} / {parsed.internships.length}</li>
            <li><FolderGit2 size={16} /> Project items: {parsed.projects.length}</li>
            <li><CheckCircle2 size={16} /> Certifications: {parsed.certifications.length}</li>
          </ul>
        </div>
      </section>

      <section className="card">
        <div className="section-header">
          <h3>Skill Coverage Comparison</h3>
          <span className="badge">Deterministic Formula</span>
        </div>
        <p className="muted formula-note">
          Skill Coverage (%) = (Matched Required Skills / Total Required Skills) × 100.
          Measures overlap with listed role requirements — not hiring probability.
        </p>
        <SkillCoverageChart recommendations={recommendations} />
      </section>

      <section className="card">
        <h3>Categorized Skills ({parsed.skills.length})</h3>
        {Object.keys(parsed.categorized_skills).length === 0 ? (
          <p className="muted">No recognized skills matched the skill taxonomy.</p>
        ) : (
          <div className="category-grid">
            {Object.entries(parsed.categorized_skills).map(([category, skills]) => (
              <div key={category} className="category-box">
                <h4>{category}</h4>
                <div className="chip-row">
                  {skills.map((skill) => <span key={skill} className="chip chip-matched">{skill}</span>)}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <div className="section-header">
          <h3><Sparkles size={18} className="inline-icon" /> AI Resume Insights (Google Gemini)</h3>
          <span className={`badge ${aiStatus === 'generated' ? 'badge-rag-ok' : 'badge-rag-pending'}`}>
            {aiStatus === 'generated' ? 'AI Generated' : aiStatus === 'error_fallback' ? 'Fallback Mode' : 'Setup Needed'}
          </span>
        </div>

        {aiInsights ? (
          <div className="ai-insights-stack">
            <p>{aiInsights.summary}</p>
            <div className="grid-two">
              <div>
                <h4><CheckCircle2 size={15} className="inline-icon ok-text" /> Strong Points</h4>
                <ul className="plain-list">
                  {aiInsights.strong_points.map((item) => <li key={item}>{item}</li>)}
                </ul>
                {aiInsights.technical_skills_highlights.length > 0 && (
                  <>
                    <h4 className="subhead">Technical Skill Highlights</h4>
                    <ul className="plain-list">
                      {aiInsights.technical_skills_highlights.map((item) => <li key={item}>{item}</li>)}
                    </ul>
                  </>
                )}
              </div>
              <div>
                <h4><AlertTriangle size={15} className="inline-icon warn-text" /> Areas for Improvement</h4>
                <ul className="plain-list">
                  {aiInsights.areas_for_improvement.map((item) => <li key={item}>{item}</li>)}
                </ul>
                {aiInsights.soft_skills_with_evidence.length > 0 && (
                  <>
                    <h4 className="subhead">Evidence-Backed Soft Skills</h4>
                    <ul className="plain-list">
                      {aiInsights.soft_skills_with_evidence.map((item) => <li key={item}>{item}</li>)}
                    </ul>
                  </>
                )}
              </div>
            </div>
            <p className="muted small-paragraph">
              <strong>Education Summary:</strong> {aiInsights.education_summary}<br />
              <strong>Experience Summary:</strong> {aiInsights.experience_summary}
            </p>
            {aiInsights.missing_or_unclear_information.length > 0 && (
              <div>
                <h4 className="subhead">Missing or Unclear Information</h4>
                <ul className="plain-list muted">
                  {aiInsights.missing_or_unclear_information.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <div className="grid-two">
            <div>
              <p className="muted small-paragraph">{aiMessage}</p>
              <h4 className="subhead">Rule-Based Strengths</h4>
              <ul className="plain-list">
                {analysis.strengths.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </div>
            <div>
              <h4 className="subhead">Rule-Based Improvement Suggestions</h4>
              <ul className="plain-list">
                {analysis.improvement_suggestions.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </div>
          </div>
        )}
      </section>

      {aiRoadmap && (
        <section className="card">
          <div className="section-header">
            <h3><Map size={18} className="inline-icon" /> Personalized Learning Roadmap: {aiRoadmap.target_role}</h3>
            <span className="badge badge-rag-ok">Gemini + RAG</span>
          </div>
          <RoadmapView roadmap={aiRoadmap} />
        </section>
      )}

      {ragUsed && ragMatches.length > 0 && (
        <section className="card">
          <div className="section-header">
            <h3><Database size={18} className="inline-icon" /> Semantic Matches (RAG / ChromaDB)</h3>
            <span className="badge badge-rag-ok">Source References</span>
          </div>
          <p className="muted formula-note">Sources: {ragSources.join(', ')}</p>
          <div className="roles-grid">
            {ragMatches.map((match) => (
              <article key={`${match.source}-${match.role_id}`} className="role-card">
                <div className="role-card-top">
                  <h4>{match.role_title}</h4>
                  <span className="score-badge">{(match.similarity_score * 100).toFixed(1)}% similarity</span>
                </div>
                <p className="muted small-paragraph">{match.context_excerpt}</p>
                <div className="small-text muted">Source: <code>{match.source}</code></div>
              </article>
            ))}
          </div>
        </section>
      )}

      <div className="card cta-strip no-print">
        <div>
          <h3>Have questions about your results?</h3>
          <p className="muted small-paragraph">Open the RAG + Gemini Career Chatbot with your resume context ready.</p>
        </div>
        <button type="button" className="primary-btn" onClick={() => onNavigate('chatbot')}>
          <MessageSquare size={16} /> Ask Career Chatbot
        </button>
      </div>
    </div>
  );
}
