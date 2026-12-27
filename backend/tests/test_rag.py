"""Phase 3 tests for document loading, chunking, ChromaDB persistence, retrieval, and RAG API."""

from __future__ import annotations

import math
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ParsedResume
from app.rag.document_loader import load_knowledge_documents
from app.rag.text_splitter import chunk_documents, split_text
from app.rag.vector_store import ChromaVectorStore
from app.services.rag_service import RAGService


class DeterministicKeywordEmbedder:
    """Fast, offline, deterministic bag-of-concepts embedder for automated RAG tests."""

    model_name = "mock-deterministic-embedder"

    _CONCEPTS = [
        ("sql", "excel", "pandas", "dashboard", "visualization", "kpi", "analyst"),
        ("statistics", "scikit-learn", "predictive", "regression", "classification", "scientist"),
        ("pytorch", "tensorflow", "docker", "mlops", "deployment", "inference", "pipeline"),
        ("fastapi", "django", "flask", "pytest", "rest", "api", "backend", "postgresql"),
        ("llm", "rag", "embeddings", "chromadb", "prompt", "gemini", "generative", "nlp"),
        ("requirements", "stakeholder", "jira", "scrum", "agile", "business", "process"),
    ]

    def _encode_one(self, text: str) -> list[float]:
        lowered = text.lower()
        vec = [0.01] * len(self._CONCEPTS)
        for idx, keywords in enumerate(self._CONCEPTS):
            score = sum(lowered.count(kw) for kw in keywords)
            vec[idx] += float(score)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Query text cannot be empty.")
        return self._encode_one(cleaned)


def test_load_knowledge_documents_skips_empty_and_missing(tmp_path: Path) -> None:
    missing_dir = tmp_path / "does_not_exist"
    assert load_knowledge_documents(missing_dir) == []

    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    (kb_dir / "empty.txt").write_text("   \n  ", encoding="utf-8")
    (kb_dir / "sample_role.txt").write_text(
        "Role Title: Sample Role\nRole ID: sample_role\n\nSQL and Excel analysis.",
        encoding="utf-8",
    )

    docs = load_knowledge_documents(kb_dir)
    assert len(docs) == 1
    assert docs[0].source == "sample_role.txt"
    assert docs[0].title == "Sample Role"
    assert docs[0].role_id == "sample_role"


def test_text_splitter_overlap_and_validation() -> None:
    long_text = " ".join(f"Sentence number {i} covers Python SQL and RAG." for i in range(40))
    chunks = split_text(long_text, chunk_size=220, chunk_overlap=40)
    assert len(chunks) > 2
    assert all(len(c) > 0 for c in chunks)

    # Overlap check: trailing text of chunk 0 shares words with start of chunk 1.
    tail_words = set(chunks[0].split()[-5:])
    head_words = set(chunks[1].split()[:10])
    assert tail_words & head_words

    with pytest.raises(ValueError):
        split_text("abc", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=100, chunk_overlap=100)


def test_chunk_documents_creates_unique_ids_and_metadata(tmp_path: Path) -> None:
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    (kb_dir / "data_analyst.txt").write_text(
        "Role Title: Data Analyst\nRole ID: data_analyst\n\n" + ("SQL Excel Pandas dashboard KPI. " * 40),
        encoding="utf-8",
    )
    docs = load_knowledge_documents(kb_dir)
    chunks = chunk_documents(docs, chunk_size=300, chunk_overlap=50)
    assert len(chunks) >= 2
    ids = [c.chunk_id for c in chunks]
    assert len(ids) == len(set(ids))
    assert chunks[0].to_metadata()["source"] == "data_analyst.txt"
    assert chunks[0].to_metadata()["role_id"] == "data_analyst"


def test_chromadb_persistence_deduplication_and_relevance(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    db_dir = tmp_path / "chroma_test_db"
    embedder = DeterministicKeywordEmbedder()

    rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=db_dir,
        collection_name="test_careers",
        embedder=embedder,
        chunk_size=600,
        chunk_overlap=100,
        top_k=4,
    )

    # First index
    first = rag.index_knowledge_base()
    assert first.status == "indexed"
    assert first.documents_processed >= 6
    assert first.chunks_indexed > 0

    # Re-index without reset: must NOT create duplicate chunks.
    second = rag.index_knowledge_base()
    assert second.chunks_indexed == first.chunks_indexed

    # Create a brand new RAGService instance pointing to the same disk path to verify persistence.
    reopened = RAGService(
        knowledge_dir=kb_dir,
        persist_path=db_dir,
        collection_name="test_careers",
        embedder=embedder,
    )
    status = reopened.get_status()
    assert status.rag_ready is True
    assert status.indexed_chunk_count == first.chunks_indexed

    # Semantic search relevance checks
    ba_hits = reopened.semantic_search("requirements gathering stakeholder Jira agile process", top_k=3)
    assert len(ba_hits) > 0
    assert any(hit.source == "business_analyst.txt" for hit in ba_hits)

    rag_hits = reopened.semantic_search("LLM RAG embeddings ChromaDB prompt engineering", top_k=3)
    assert any(hit.source in {"generative_ai_developer.txt", "ai_engineer.txt"} for hit in rag_hits)

    # Resume retrieval check
    parsed = ParsedResume(
        skills=["SQL", "Excel", "Pandas", "Data Visualization", "Power BI"],
        education=["B.Sc Statistics"],
        experience=["Created KPI dashboards using SQL and Excel"],
    )
    role_matches = reopened.retrieve_for_resume(parsed, top_k=3)
    assert len(role_matches) > 0
    assert any(m.source == "data_analyst.txt" for m in role_matches)


def test_rag_answer_empty_kb_and_catalog_fallback(tmp_path: Path) -> None:
    empty_kb = tmp_path / "empty_kb"
    empty_kb.mkdir()
    db_dir = tmp_path / "empty_db"
    rag = RAGService(
        knowledge_dir=empty_kb,
        persist_path=db_dir,
        collection_name="empty_test",
        embedder=DeterministicKeywordEmbedder(),
    )

    assert rag.get_status().rag_status == "empty_knowledge_base"
    index_res = rag.index_knowledge_base()
    assert index_res.status == "empty"
    assert index_res.chunks_indexed == 0

    # Asking against an unindexed DB falls back gracefully instead of crashing.
    fallback = rag.answer_question("Which job role matches my skills?", skills=["Python", "SQL"])
    assert fallback.mode == "catalog_fallback"
    assert len(fallback.answer) > 0


def test_rag_answer_with_sources_and_missing_resume_notice(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    db_dir = tmp_path / "rag_qa_db"
    rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=db_dir,
        collection_name="qa_test",
        embedder=DeterministicKeywordEmbedder(),
        min_similarity=0.1,
    )
    rag.index_knowledge_base()

    # With resume skills
    ans_with_skills = rag.answer_question(
        question="What skills am I missing for a Data Scientist role?",
        skills=["Python", "SQL", "Pandas"],
        target_role="Data Scientist",
    )
    assert ans_with_skills.mode == "rag_chromadb"
    assert ans_with_skills.retrieval_used is True
    assert len(ans_with_skills.sources) > 0
    assert len(ans_with_skills.source_details) > 0
    assert "Data Scientist" in ans_with_skills.answer

    # Without resume skills
    ans_without_skills = rag.answer_question(question="Which job role matches my skills?")
    assert ans_without_skills.mode == "rag_chromadb"
    assert "No resume skills were provided" in ans_without_skills.answer


def test_rag_endpoints_with_mocked_service(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    db_dir = tmp_path / "api_rag_db"
    fake_rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=db_dir,
        collection_name="api_test",
        embedder=DeterministicKeywordEmbedder(),
        min_similarity=0.1,
    )

    client = TestClient(app)
    with patch("app.routes.career_routes.get_rag_service", return_value=fake_rag), patch(
        "app.routes.resume_routes.get_rag_service", return_value=fake_rag
    ):
        # Status before indexing
        st_before = client.get("/api/career/knowledge-base/status")
        assert st_before.status_code == 200
        assert st_before.json()["rag_ready"] is False

        # Trigger indexing via API
        idx = client.post("/api/career/knowledge-base/index", json={"reset": True})
        assert idx.status_code == 200
        assert idx.json()["status"] == "indexed"
        assert idx.json()["chunks_indexed"] > 0

        # Status after indexing
        st_after = client.get("/api/career/knowledge-base/status")
        assert st_after.status_code == 200
        assert st_after.json()["rag_ready"] is True

        # Semantic search endpoint
        search = client.post(
            "/api/career/search",
            json={"query": "LLM RAG embeddings ChromaDB prompt", "top_k": 3},
        )
        assert search.status_code == 200
        assert search.json()["rag_ready"] is True
        assert search.json()["total_results"] == 3

        # Short query validation
        bad_search = client.post("/api/career/search", json={"query": "a"})
        assert bad_search.status_code == 422

        # RAG Q&A endpoint
        ask = client.post(
            "/api/career/ask",
            json={"question": "How can I become a Machine Learning Engineer?", "skills": ["Python", "Docker"]},
        )
        assert ask.status_code == 200
        body = ask.json()
        assert body["mode"] == "rag_chromadb"
        assert body["retrieval_used"] is True
        assert len(body["sources"]) > 0

        # Invalid short question still returns 422
        bad_ask = client.post("/api/career/ask", json={"question": "hi"})
        assert bad_ask.status_code == 422


def test_empty_vector_store_query_returns_empty_list(tmp_path: Path) -> None:
    store = ChromaVectorStore(persist_path=tmp_path / "never_created", collection_name="missing")
    assert store.query_similar([0.1, 0.2, 0.3], top_k=3) == []
    assert store.get_stats().chunk_count == 0


def test_rag_insufficient_context_abstains_honestly(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=tmp_path / "threshold_db",
        collection_name="threshold_test",
        embedder=DeterministicKeywordEmbedder(),
        min_similarity=0.9999,  # Force below-threshold abstention
    )
    rag.index_knowledge_base()
    response = rag.answer_question("Tell me about underwater basket weaving")
    assert response.mode == "rag_insufficient_context"
    assert response.retrieval_used is True
    assert response.sources == []
    assert "could not find enough relevant information" in response.answer.lower()
