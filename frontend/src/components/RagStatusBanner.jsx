import { useState } from 'react';
import { Database, RefreshCw, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { extractApiError, indexKnowledgeBase } from '../services/api.js';

export default function RagStatusBanner({ ragStatus, onRefresh, statusError }) {
  const [indexing, setIndexing] = useState(false);
  const [actionMessage, setActionMessage] = useState('');
  const [actionError, setActionError] = useState('');

  const handleIndex = async () => {
    setIndexing(true);
    setActionMessage('');
    setActionError('');
    try {
      const result = await indexKnowledgeBase(false);
      setActionMessage(result.message);
      await onRefresh();
    } catch (err) {
      setActionError(extractApiError(err));
    } finally {
      setIndexing(false);
    }
  };

  const isReady = Boolean(ragStatus?.rag_ready);

  return (
    <section className="card rag-status-card">
      <div className="section-header">
        <div className="rag-title-row">
          <Database size={18} className={isReady ? 'ok-text' : 'warn-text'} />
          <h3>RAG Knowledge Base (ChromaDB)</h3>
        </div>
        <span className={`badge ${isReady ? 'badge-rag-ok' : 'badge-rag-pending'}`}>
          {isReady ? (
            <>
              <CheckCircle2 size={13} className="inline-icon" /> Indexed &amp; Ready
            </>
          ) : (
            <>
              <AlertCircle size={13} className="inline-icon" />{' '}
              {ragStatus ? ragStatus.rag_status : 'Checking...'}
            </>
          )}
        </span>
      </div>

      {statusError ? (
        <p className="error-text">{statusError}</p>
      ) : ragStatus ? (
        <>
          <p className="muted small-paragraph">{ragStatus.note}</p>
          <div className="rag-meta-row">
            <span>Documents: <strong>{ragStatus.document_count}</strong></span>
            <span>Indexed Chunks: <strong>{ragStatus.indexed_chunk_count}</strong></span>
            <span>Model: <strong>{ragStatus.embedding_model}</strong></span>
          </div>
          <div className="rag-actions">
            <button
              type="button"
              className="secondary-btn"
              onClick={handleIndex}
              disabled={indexing}
            >
              {indexing ? (
                <>
                  <Loader2 size={15} className="spin" /> Indexing Knowledge Base...
                </>
              ) : (
                <>
                  <RefreshCw size={15} /> {isReady ? 'Re-index Knowledge Base' : 'Index Knowledge Base'}
                </>
              )}
            </button>
            <button type="button" className="text-btn" onClick={onRefresh} disabled={indexing}>
              Refresh Status
            </button>
          </div>
          {actionMessage && <p className="ok-text small-text">{actionMessage}</p>}
          {actionError && <p className="error-text">{actionError}</p>}
        </>
      ) : (
        <p className="muted small-paragraph">Loading RAG status...</p>
      )}
    </section>
  );
}
