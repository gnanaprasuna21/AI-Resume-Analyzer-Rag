import { ShieldCheck, ArrowRight, CheckCircle2 } from 'lucide-react';
import UploadForm from '../components/UploadForm.jsx';
import RagStatusBanner from '../components/RagStatusBanner.jsx';

export default function AnalyzerPage({
  onAnalyze,
  isLoading,
  errorMessage,
  ragStatus,
  ragError,
  onRefreshRag,
  hasResult,
  onOpenDashboard,
}) {
  return (
    <div className="page-stack">
      <div className="page-title-block">
        <h1>Resume Analyzer</h1>
        <p className="muted">
          Upload your PDF or DOCX resume to extract skills, calculate role coverage scores, retrieve
          relevant career context via ChromaDB, and generate Google Gemini insights.
        </p>
      </div>

      <RagStatusBanner
        ragStatus={ragStatus}
        onRefresh={onRefreshRag}
        statusError={ragError}
      />

      <UploadForm
        onAnalyze={onAnalyze}
        isLoading={isLoading}
        errorMessage={errorMessage}
      />

      {hasResult && (
        <div className="card success-banner">
          <div>
            <strong><CheckCircle2 size={16} className="inline-icon ok-text" /> Latest analysis is ready!</strong>
            <p className="muted small-paragraph">View your skill coverage chart, AI insights, and learning roadmap on the dashboard.</p>
          </div>
          <button type="button" className="primary-btn" onClick={onOpenDashboard}>
            Open Dashboard <ArrowRight size={16} />
          </button>
        </div>
      )}

      <section className="card privacy-card">
        <h3><ShieldCheck size={18} className="inline-icon ok-text" /> Privacy &amp; Data Handling</h3>
        <ul className="plain-list muted small-paragraph">
          <li>Uploaded resumes are parsed strictly in memory and are <strong>never saved permanently</strong> on disk or added to ChromaDB.</li>
          <li>When Google Gemini is configured, only structured resume facts (skills, education, experience, internships, projects, certifications — <strong>excluding email and phone number</strong>) are sent to generate insights.</li>
          <li>Skill coverage scores measure overlap with role requirements and are <strong>not</strong> predictions of getting hired.</li>
        </ul>
      </section>
    </div>
  );
}
