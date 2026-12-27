"""Integration tests for Phase 2 FastAPI REST endpoints."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from unittest.mock import patch

import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.gemini_service import GeminiService
from app.services.rag_service import RAGService

client = TestClient(app)


@pytest.fixture(autouse=True)
def _isolate_external_services(tmp_path: Path):
    """Keep Phase 2 API tests isolated from local chroma_db and real Gemini keys."""
    empty_rag = RAGService(
        knowledge_dir=tmp_path / "empty_kb",
        persist_path=tmp_path / "empty_chroma",
        collection_name="phase2_isolated",
    )
    unconfigured_gemini = GeminiService(api_key="", model_name="")
    with patch("app.routes.resume_routes.get_rag_service", return_value=empty_rag), patch(
        "app.routes.career_routes.get_rag_service", return_value=empty_rag
    ), patch("app.routes.resume_routes.get_gemini_service", return_value=unconfigured_gemini), patch(
        "app.routes.career_routes.get_gemini_service", return_value=unconfigured_gemini
    ):
        yield


def _create_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _create_docx_bytes(lines: list[str]) -> bytes:
    paragraphs = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines)
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paragraphs}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", xml)
    return buf.getvalue()


SAMPLE_TEXT = """Priya Verma
priya.verma@example.com
Education
B.Sc Data Science
Skills
Python, SQL, Excel, Pandas, Data Visualization, Statistics, Data Cleaning, Power BI
Projects
Sales Analytics Dashboard using SQL and Power BI
"""


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "pdf" in data["supported_upload_formats"]
    assert "docx" in data["supported_upload_formats"]


def test_cors_header_allows_configured_origin() -> None:
    response = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_analyze_pdf_resume_endpoint() -> None:
    pdf_bytes = _create_pdf_bytes(SAMPLE_TEXT)
    response = client.post(
        "/api/resume/analyze",
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["file_type"] == "pdf"
    assert data["parsed_resume"]["candidate_name"] == "Priya Verma"
    assert data["parsed_resume"]["email"] == "priya.verma@example.com"
    assert data["recommendations"][0]["role_id"] == "data_analyst"
    assert data["recommendations"][0]["skill_coverage_percent"] == 100.0


def test_analyze_docx_resume_endpoint() -> None:
    docx_bytes = _create_docx_bytes(SAMPLE_TEXT.splitlines())
    response = client.post(
        "/api/resume/analyze",
        files={
            "file": (
                "priya_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["file_type"] == "docx"
    assert "Python" in data["parsed_resume"]["skills"]


def test_analyze_rejects_invalid_file_type() -> None:
    response = client.post(
        "/api/resume/analyze",
        files={"file": ("resume.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_analyze_rejects_empty_pdf() -> None:
    response = client.post(
        "/api/resume/analyze",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400


def test_analyze_rejects_blank_scanned_pdf() -> None:
    blank = _create_pdf_bytes("")
    response = client.post(
        "/api/resume/analyze",
        files={"file": ("scanned.pdf", blank, "application/pdf")},
    )
    assert response.status_code == 422


def test_list_roles_endpoint() -> None:
    response = client.get("/api/career/roles")
    assert response.status_code == 200
    data = response.json()
    assert data["total_roles"] == 7


def test_career_recommend_endpoint() -> None:
    response = client.post(
        "/api/career/recommend",
        json={
            "skills": ["Python", "Generative AI", "LLM", "RAG", "Prompt Engineering", "Embeddings", "Vector Database", "REST API"],
            "education": ["B.Tech AI"],
            "experience": ["Built a ChromaDB chatbot"],
            "top_k": 3,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["recommendations"][0]["role_id"] == "generative_ai_developer"
    assert data["recommendations"][0]["skill_coverage_percent"] == 100.0


def test_career_ask_comparison_and_match() -> None:
    cmp_resp = client.post(
        "/api/career/ask",
        json={"question": "What is the difference between Data Analyst and Data Scientist?"},
    )
    assert cmp_resp.status_code == 200
    assert "Data Analyst vs Data Scientist" in cmp_resp.json()["answer"]

    match_resp = client.post(
        "/api/career/ask",
        json={"question": "Which job role matches my skills?", "skills": ["Python", "SQL", "Pandas", "Excel"]},
    )
    assert match_resp.status_code == 200
    assert "skill coverage" in match_resp.json()["answer"].lower()


def test_career_ask_validates_short_question() -> None:
    response = client.post("/api/career/ask", json={"question": "hi"})
    assert response.status_code == 422


def test_knowledge_base_status_endpoint() -> None:
    response = client.get("/api/career/knowledge-base/status")
    assert response.status_code == 200
    data = response.json()
    assert "rag_status" in data


def test_analyze_rejects_oversized_file() -> None:
    oversized = b"%PDF-1.4\n" + (b"x" * (5 * 1024 * 1024 + 10))
    response = client.post(
        "/api/resume/analyze",
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert response.status_code == 413


def test_analyze_rejects_corrupted_pdf_and_docx() -> None:
    bad_pdf = client.post(
        "/api/resume/analyze",
        files={"file": ("corrupt.pdf", b"%PDF-1.4\ngarbage-not-a-valid-xref", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    bad_docx = client.post(
        "/api/resume/analyze",
        files={
            "file": (
                "corrupt.docx",
                b"PK\x03\x04corrupted-zip-data",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert bad_docx.status_code == 400


def test_global_exception_handler_hides_internal_errors() -> None:
    safe_client = TestClient(app, raise_server_exceptions=False)
    with patch("app.routes.career_routes.recommend_roles", side_effect=RuntimeError("secret internal boom")):
        response = safe_client.post("/api/career/recommend", json={"skills": ["Python"]})
    assert response.status_code == 500
    assert "secret internal boom" not in response.text
    assert "unexpected server error" in response.json()["detail"].lower()
