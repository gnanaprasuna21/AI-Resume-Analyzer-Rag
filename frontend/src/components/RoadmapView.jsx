import { Layers, Wrench, Rocket, ListOrdered } from 'lucide-react';

export default function RoadmapView({ roadmap }) {
  if (!roadmap) return null;

  return (
    <div className="roadmap-view">
      <div className="roadmap-stages">
        <div className="stage-card stage-beginner">
          <h4><Layers size={15} className="inline-icon" /> Beginner</h4>
          {roadmap.beginner_skills?.length ? (
            <ul className="plain-list">
              {roadmap.beginner_skills.map((item) => <li key={item}>{item}</li>)}
            </ul>
          ) : (
            <p className="muted small-paragraph">No beginner items listed.</p>
          )}
        </div>

        <div className="stage-card stage-intermediate">
          <h4><Layers size={15} className="inline-icon" /> Intermediate</h4>
          {roadmap.intermediate_skills?.length ? (
            <ul className="plain-list">
              {roadmap.intermediate_skills.map((item) => <li key={item}>{item}</li>)}
            </ul>
          ) : (
            <p className="muted small-paragraph">No intermediate items listed.</p>
          )}
        </div>

        <div className="stage-card stage-advanced">
          <h4><Layers size={15} className="inline-icon" /> Advanced</h4>
          {roadmap.advanced_skills?.length ? (
            <ul className="plain-list">
              {roadmap.advanced_skills.map((item) => <li key={item}>{item}</li>)}
            </ul>
          ) : (
            <p className="muted small-paragraph">No advanced items listed.</p>
          )}
        </div>
      </div>

      {(roadmap.suggested_learning_order?.length > 0 || roadmap.project_ideas?.length > 0) && (
        <div className="grid-two roadmap-bottom">
          {roadmap.suggested_learning_order?.length > 0 && (
            <div>
              <h4 className="subhead"><ListOrdered size={15} className="inline-icon" /> Suggested Learning Order</h4>
              <ol className="ordered-list">
                {roadmap.suggested_learning_order.map((step) => <li key={step}>{step}</li>)}
              </ol>
            </div>
          )}

          {roadmap.project_ideas?.length > 0 && (
            <div>
              <h4 className="subhead"><Rocket size={15} className="inline-icon" /> Portfolio Project Ideas</h4>
              <ul className="plain-list">
                {roadmap.project_ideas.map((idea) => <li key={idea}>{idea}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}

      {roadmap.recommended_tools?.length > 0 && (
        <div className="sources-box">
          <strong><Wrench size={14} className="inline-icon" /> Recommended Tools:</strong>{' '}
          {roadmap.recommended_tools.map((tool) => (
            <span key={tool} className="chip chip-source">{tool}</span>
          ))}
        </div>
      )}

      {roadmap.sources?.length > 0 && (
        <p className="small-text muted">
          Grounded in sources: {roadmap.sources.join(', ')}
        </p>
      )}
    </div>
  );
}
