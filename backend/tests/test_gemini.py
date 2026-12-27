"""Phase 4 unit & API tests for Google Gemini integration (all external API calls mocked)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ParsedResume
from app.rag.vector_store import RetrievedChunk
from app.services.gemini_service import GeminiService, GeminiServiceError
from app.services.job_matcher import recommend_roles
from app.services.rag_service import RAGService
from tests.test_rag import DeterministicKeywordEmbedder


class FakeGeminiClient:
    """Minimal fake google.genai.Client matching client.models.generate_content(...)"""

    def __init__(self, response_text: str | None = None, raise_error: Exception | None = None) -> None:
        self._response_text = response_text
        self._raise_error = raise_error
        self.last_call = None
        self.models = self

    def generate_content(self, model: str, contents: str, config=None):
        self.last_call = {"model": model, "contents": contents, "config": config}
        if self._raise_error is not None:
            raise self._raise_error
        return SimpleNamespace(text=self._response_text)


def _sample_chunk(source: str = "data_scientist.txt") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"{source}::chunk::0",
        text="Required Skills: Python, SQL, Pandas, NumPy, Statistics, Machine Learning, Scikit-learn.",
        source=source,
        title="Data Scientist",
        role_id="data_scientist",
        chunk_index=0,
        distance=0.15,
        similarity_score=0.85,
    )


def _sample_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_gemini_status_missing_key_and_placeholder_model() -> None:
    no_key = GeminiService(api_key="", model_name="your_supported_gemini_model")
    st1 = no_key.get_status()
    assert st1.gemini_key_configured is False
    assert st1.gemini_ready is False
    assert "GEMINI_API_KEY" in st1.message

    placeholder_model = GeminiService(api_key="fake-test-key", model_name="your_supported_gemini_model")
    st2 = placeholder_model.get_status()
    assert st2.gemini_key_configured is True
    assert st2.gemini_model_configured is False
    assert st2.gemini_ready is False
    assert "GEMINI_MODEL" in st2.message

    ready = GeminiService(api_key="fake-test-key", model_name="gemini-test-model")
    st3 = ready.get_status()
    assert st3.gemini_ready is True
    assert st3.configured_model == "gemini-test-model"
    # Never expose key in status output
    assert "fake-test-key" not in st3.model_dump_json()


def test_analyze_resume_structured_output_and_malformed_json() -> None:
    valid_payload = {
        "summary": "Strong Python and SQL foundation.",
        "technical_skills_highlights": ["Python", "SQL", "Pandas"],
        "soft_skills_with_evidence": [],
        "education_summary": "B.Sc Data Science listed.",
        "experience_summary": "No work experience detected.",
        "strong_points": ["Relevant coursework and projects"],
        "areas_for_improvement": ["Add measurable project metrics"],
        "missing_or_unclear_information": ["Work experience section missing"],
    }
    client = FakeGeminiClient(response_text=json.dumps(valid_payload))
    service = GeminiService(api_key="fake", model_name="gemini-test", client=client)

    parsed = ParsedResume(skills=["Python", "SQL", "Pandas"], education=["B.Sc Data Science"])
    roles = recommend_roles(parsed.skills, top_k=3)
    insights = service.analyze_resume(parsed, roles, rag_chunks=[_sample_chunk()])
    assert insights.summary == "Strong Python and SQL foundation."
    assert "Python" in insights.technical_skills_highlights

    bad_service = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(response_text="{not valid json"),
    )
    with pytest.raises(GeminiServiceError):
        bad_service.analyze_resume(parsed, roles)


def test_generate_learning_roadmap_restricts_sources_to_retrieved() -> None:
    payload = {
        "target_role": "Data Scientist",
        "beginner_skills": ["Statistics"],
        "intermediate_skills": ["Scikit-learn", "Feature Engineering"],
        "advanced_skills": ["Deep Learning"],
        "recommended_tools": ["Jupyter", "Git"],
        "project_ideas": ["Build a churn classifier with cross-validation"],
        "suggested_learning_order": ["Statistics", "Scikit-learn", "Feature Engineering"],
        "sources": ["hallucinated_file.txt"],
    }
    service = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(response_text=json.dumps(payload)),
    )
    roadmap = service.generate_learning_roadmap(
        target_role="Data Scientist",
        current_skills=["Python", "SQL"],
        missing_skills=["Statistics", "Scikit-learn"],
        rag_chunks=[_sample_chunk("data_scientist.txt")],
    )
    assert roadmap.sources == ["data_scientist.txt"]
    assert roadmap.target_role == "Data Scientist"


def test_answer_question_with_gemini_and_error_handling() -> None:
    service = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(response_text="Focus on Statistics and Scikit-learn (data_scientist.txt)."),
    )
    answer, sources = service.answer_career_question(
        question="What skills am I missing for Data Scientist?",
        rag_chunks=[_sample_chunk("data_scientist.txt")],
        candidate_skills=["Python", "SQL"],
    )
    assert "Statistics" in answer
    assert sources == ["data_scientist.txt"]

    failing = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(raise_error=RuntimeError("quota exceeded")),
    )
    with pytest.raises(GeminiServiceError):
        failing.answer_career_question("Any question?", [_sample_chunk()])


def test_api_resume_and_ask_with_gemini_and_fallback(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    fake_rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=tmp_path / "phase4_chroma",
        collection_name="phase4_test",
        embedder=DeterministicKeywordEmbedder(),
        min_similarity=0.1,
    )
    fake_rag.index_knowledge_base()

    insights_json = json.dumps({
        "summary": "Solid Python/SQL base.",
        "technical_skills_highlights": ["Python", "SQL"],
        "soft_skills_with_evidence": [],
        "education_summary": "B.Tech CS",
        "experience_summary": "Internship noted.",
        "strong_points": ["Strong core skills"],
        "areas_for_improvement": ["Quantify outcomes"],
        "missing_or_unclear_information": [],
    })
    roadmap_json = json.dumps({
        "target_role": "Data Scientist",
        "beginner_skills": ["Statistics"],
        "intermediate_skills": ["Scikit-learn"],
        "advanced_skills": ["Model Evaluation"],
        "recommended_tools": ["Jupyter"],
        "project_ideas": ["Regression case study"],
        "suggested_learning_order": ["Statistics", "Scikit-learn"],
        "sources": ["data_scientist.txt"],
    })

    # Return insights first, then roadmap, then Q&A text.
    class SequencingClient:
        def __init__(self) -> None:
            self.calls = 0
            self.models = self

        def generate_content(self, model: str, contents: str, config=None):
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(text=insights_json)
            if self.calls == 2:
                return SimpleNamespace(text=roadmap_json)
            return SimpleNamespace(text="Grounded Gemini answer citing data_scientist.txt.")

    fake_gemini = GeminiService(api_key="fake", model_name="gemini-test", client=SequencingClient())
    api_client = TestClient(app)

    with patch("app.routes.resume_routes.get_rag_service", return_value=fake_rag), patch(
        "app.routes.career_routes.get_rag_service", return_value=fake_rag
    ), patch("app.routes.resume_routes.get_gemini_service", return_value=fake_gemini), patch(
        "app.routes.career_routes.get_gemini_service", return_value=fake_gemini
    ):
        # Status endpoint never leaks key
        st = api_client.get("/api/career/gemini/status")
        assert st.status_code == 200
        assert st.json()["gemini_ready"] is True
        assert "fake" not in st.text

        # Resume analyze uses RAG + Gemini
        pdf_bytes = _sample_pdf("Riya Rao\nriya@example.com\nEducation\nB.Tech CS\nSkills\nPython, SQL, Pandas")
        res = api_client.post(
            "/api/resume/analyze",
            files={"file": ("riya.pdf", pdf_bytes, "application/pdf")},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["ai_status"] == "generated"
        assert data["analysis_mode"] == "rag_plus_gemini"
        assert data["ai_insights"]["summary"] == "Solid Python/SQL base."
        assert data["ai_learning_roadmap"] is not None

        # Career Q&A uses RAG + Gemini
        ask = api_client.post(
            "/api/career/ask",
            json={"question": "How do I become a Data Scientist?", "skills": ["Python", "SQL"]},
        )
        assert ask.status_code == 200
        assert ask.json()["mode"] == "rag_gemini"
        assert ask.json()["retrieval_used"] is True
        assert len(ask.json()["sources"]) > 0

    # Verify graceful fallback when Gemini fails
    failing_gemini = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(raise_error=RuntimeError("API down")),
    )
    with patch("app.routes.career_routes.get_rag_service", return_value=fake_rag), patch(
        "app.routes.career_routes.get_gemini_service", return_value=failing_gemini
    ):
        fallback_ask = api_client.post(
            "/api/career/ask",
            json={"question": "How do I become a Data Scientist?", "skills": ["Python", "SQL"]},
        )
        assert fallback_ask.status_code == 200
        assert fallback_ask.json()["mode"] == "rag_chromadb"


def test_roadmap_endpoint_with_gemini_and_rule_based_fallback(tmp_path: Path) -> None:
    kb_dir = Path(__file__).resolve().parent.parent / "app" / "data" / "job_descriptions"
    fake_rag = RAGService(
        knowledge_dir=kb_dir,
        persist_path=tmp_path / "roadmap_chroma",
        collection_name="roadmap_test",
        embedder=DeterministicKeywordEmbedder(),
        min_similarity=0.1,
    )
    fake_rag.index_knowledge_base()
    api_client = TestClient(app)

    roadmap_json = json.dumps({
        "target_role": "AI Engineer",
        "beginner_skills": ["NLP"],
        "intermediate_skills": ["LLM", "Prompt Engineering"],
        "advanced_skills": ["RAG Evaluation"],
        "recommended_tools": ["ChromaDB", "FastAPI"],
        "project_ideas": ["Build a grounded Q&A assistant"],
        "suggested_learning_order": ["NLP", "LLM", "Prompt Engineering"],
        "sources": ["ai_engineer.txt"],
    })
    fake_gemini = GeminiService(
        api_key="fake",
        model_name="gemini-test",
        client=FakeGeminiClient(response_text=roadmap_json),
    )

    with patch("app.routes.career_routes.get_rag_service", return_value=fake_rag), patch(
        "app.routes.career_routes.get_gemini_service", return_value=fake_gemini
    ):
        res = api_client.post(
            "/api/career/roadmap",
            json={"target_role": "AI Engineer", "skills": ["Python", "Git"], "missing_skills": ["NLP", "LLM"]},
        )
        assert res.status_code == 200
        assert res.json()["mode"] == "gemini_rag"
        assert res.json()["roadmap"]["target_role"] == "AI Engineer"

    unconfigured = GeminiService(api_key="", model_name="")
    with patch("app.routes.career_routes.get_rag_service", return_value=fake_rag), patch(
        "app.routes.career_routes.get_gemini_service", return_value=unconfigured
    ):
        fb = api_client.post(
            "/api/career/roadmap",
            json={"target_role": "AI Engineer", "skills": ["Python"]},
        )
        assert fb.status_code == 200
        assert fb.json()["mode"] == "rule_based_fallback"
        assert len(fb.json()["roadmap"]["suggested_learning_order"]) > 0
