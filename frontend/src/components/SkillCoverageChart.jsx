export default function SkillCoverageChart({ recommendations = [] }) {
  if (!recommendations.length) return null;

  return (
    <div className="coverage-chart" role="img" aria-label="Skill coverage percentage chart across recommended roles">
      {recommendations.map((role) => {
        const pct = Math.min(100, Math.max(0, Number(role.skill_coverage_percent) || 0));
        const tierClass = pct >= 70 ? 'bar-high' : pct >= 40 ? 'bar-mid' : 'bar-low';
        return (
          <div key={role.role_id} className="chart-row">
            <div className="chart-label-row">
              <span className="chart-role-name">{role.role_name}</span>
              <span className="chart-pct">{pct.toFixed(1)}%</span>
            </div>
            <div className="progress-track">
              <div className={`progress-fill ${tierClass}`} style={{ width: `${pct}%` }} />
            </div>
            <div className="chart-meta">
              {role.matched_skills.length} matched · {role.missing_skills.length} missing
            </div>
          </div>
        );
      })}
    </div>
  );
}
