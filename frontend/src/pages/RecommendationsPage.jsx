import { useEffect, useState } from 'react';
import { Briefcase, Map, Loader2, AlertCircle } from 'lucide-react';
import { extractApiError, generateCareerRoadmap, getCareerRoles } from '../services/api.js';
import RoadmapView from '../components/RoadmapView.jsx';

export default function RecommendationsPage({ result, onNavigate }) {
  const [roles, setRoles] = useState([]);
  const [rolesError, setRolesError] = useState('');
  const [loadingRoleId, setLoadingRoleId] = useState('');
  const [selectedRoadmap, setSelectedRoadmap] = useState(null);
  const [roadmapError, setRoadmapError] = useState('');

  useEffect(() => {
    getCareerRoles()
      .then((data) => setRoles(data.roles || []))
      .catch((err) => setRolesError(extractApiError(err)));
  }, []);

  const extractedSkills = result?.parsed_resume?.skills || [];
  const recommendedById = new globalThis.Map(
    (result?.recommendations || []).map((rec) => [rec.role_id, rec])
  );

  const handleGenerateRoadmap = async (roleName, roleId, missingSkills = []) => {
    setLoadingRoleId(roleId);
    setRoadmapError('');
    try {
      const data = await generateCareerRoadmap(roleName, extractedSkills, missingSkills);
      setSelectedRoadmap(data);
    } catch (err) {
      setRoadmapError(extractApiError(err));
    } finally {
      setLoadingRoleId('');
    }
  };

  return (
    <div className="page-stack">
      <div className="page-title-block">
        <h1>Career Recommendations</h1>
        <p className="muted">
          Explore all 7 target roles and generate a personalized learning roadmap using ChromaDB RAG
          and Google Gemini.
          {!result && (
            <>
              {' '}
              <button type="button" className="text-btn" onClick={() => onNavigate('analyzer')}>
                Upload a resume
              </button>{' '}
              to see your matched and missing skills.
            </>
          )}
        </p>
      </div>

      {rolesError && (
        <div className="alert error-alert">
          <AlertCircle size={18} /> <span>{rolesError}</span>
        </div>
      )}

      {result?.recommendations?.length > 0 && (
        <section className="card">
          <div className="section-header">
            <h2><Briefcase size={18} className="inline-icon" /> Your Top Matched Roles</h2>
            <span className="badge">Skill Coverage Score</span>
          </div>
          <p className="muted formula-note">
            Formula: (Matched Required Skills / Total Required Skills) × 100.
            Does not represent probability of getting hired.
          </p>
          <div className="roles-grid">
            {result.recommendations.map((rec) => (
              <article key={rec.role_id} className="role-card">
                <div className="role-card-top">
                  <h3>{rec.role_name}</h3>
                  <span className="score-badge">{rec.skill_coverage_percent.toFixed(1)}% coverage</span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${Math.min(100, Math.max(0, rec.skill_coverage_percent))}%` }}
                  />
                </div>
                <p className="muted small-paragraph">{rec.suitability_explanation}</p>
                <div className="skill-group">
                  <strong>Matched:</strong>{' '}
                  {rec.matched_skills.length > 0
                    ? rec.matched_skills.map((s) => <span key={s} className="chip chip-matched">{s}</span>)
                    : <span className="muted">None yet</span>}
                </div>
                <div className="skill-group">
                  <strong>Missing:</strong>{' '}
                  {rec.missing_skills.length > 0
                    ? rec.missing_skills.map((s) => <span key={s} className="chip chip-missing">{s}</span>)
                    : <span className="muted">All listed required skills matched!</span>}
                </div>
                <div className="role-card-footer">
                  <span className="small-text muted">{rec.education_alignment}</span>
                  <button
                    type="button"
                    className="secondary-btn"
                    disabled={loadingRoleId === rec.role_id}
                    onClick={() => handleGenerateRoadmap(rec.role_name, rec.role_id, rec.missing_skills)}
                  >
                    {loadingRoleId === rec.role_id ? (
                      <><Loader2 size={14} className="spin" /> Generating...</>
                    ) : (
                      <><Map size={14} /> Generate Roadmap</>
                    )}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {roadmapError && (
        <div className="alert error-alert">
          <AlertCircle size={18} /> <span>{roadmapError}</span>
        </div>
      )}

      {selectedRoadmap && (
        <section className="card">
          <div className="section-header">
            <h2><Map size={18} className="inline-icon" /> Roadmap: {selectedRoadmap.roadmap.target_role}</h2>
            <span className="badge badge-rag-ok">{selectedRoadmap.mode}</span>
          </div>
          <p className="muted small-paragraph" style={{ marginBottom: '12px' }}>{selectedRoadmap.note}</p>
          <RoadmapView roadmap={selectedRoadmap.roadmap} />
        </section>
      )}

      <section className="card">
        <h2>All Career Roles ({roles.length})</h2>
        <div className="catalog-grid">
          {roles.map((role) => {
            const match = recommendedById.get(role.role_id);
            return (
              <article key={role.role_id} className="catalog-card">
                <div className="role-card-top">
                  <h3>{role.role_name}</h3>
                  {match && (
                    <span className="score-badge">{match.skill_coverage_percent.toFixed(0)}%</span>
                  )}
                </div>
                <p className="muted small-paragraph">{role.description}</p>
                <div className="chip-row">
                  {role.required_skills.map((skill) => (
                    <span key={skill} className="chip chip-neutral">{skill}</span>
                  ))}
                </div>
                <button
                  type="button"
                  className="text-btn"
                  disabled={loadingRoleId === role.role_id}
                  onClick={() => handleGenerateRoadmap(role.role_name, role.role_id, match?.missing_skills || [])}
                >
                  {loadingRoleId === role.role_id ? 'Generating roadmap...' : 'Generate Learning Roadmap →'}
                </button>
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}
