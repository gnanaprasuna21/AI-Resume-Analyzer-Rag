"""Unit tests for Phase 2 backend services."""

from __future__ import annotations

import io
import zipfile

import fitz
import pytest

from app.services.file_extractor import ResumeFileError, extract_resume_text
from app.services.job_matcher import calculate_skill_coverage, recommend_roles
from app.services.resume_parser import parse_resume_text
from app.services.skill_analyzer import categorize_skill_list, extract_and_categorize_skills


def _make_pdf_bytes(text: str) -> bytes:
    """Create a real text-based PDF in memory using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes(lines: list[str], include_doctype: bool = False) -> bytes:
    """Create a minimal valid DOCX archive in memory."""
    paragraphs = "".join(
        f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines
    )
    doctype = '<!DOCTYPE foo [<!ENTITY xxe "bad">]>' if include_doctype else ""
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f"{doctype}"
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paragraphs}</w:body>"
        "</w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("word/document.xml", document_xml)
    return buf.getvalue()


SAMPLE_RESUME = """Aarav Sharma
aarav.sharma@example.com | +91 9876543210

Education
B.Tech in Computer Science, ABC University, 2025

Skills
Python, SQL, FastAPI, Docker, Git, Pandas, Scikit-learn, Machine Learning, Unit Testing, REST API

Experience
Backend Developer Intern at TechCorp
Built REST APIs with FastAPI and PostgreSQL, wrote unit tests with pytest.

Projects
AI Resume Analyzer
Built a Python web application using React and ChromaDB.

Certifications
AWS Cloud Practitioner
"""


def test_extract_valid_pdf() -> None:
    pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME)
    result = extract_resume_text("resume.pdf", pdf_bytes)
    assert result.file_type == "pdf"
    assert result.page_count == 1
    assert "Aarav Sharma" in result.text
    assert "Python" in result.text


def test_extract_blank_pdf_raises_422() -> None:
    blank_pdf = _make_pdf_bytes("")
    with pytest.raises(ResumeFileError) as exc_info:
        extract_resume_text("scanned.pdf", blank_pdf)
    assert exc_info.value.status_code == 422
    assert "OCR" in exc_info.value.message


def test_extract_fake_pdf_content_raises_400() -> None:
    with pytest.raises(ResumeFileError) as exc_info:
        extract_resume_text("fake.pdf", b"not really a pdf file")
    assert exc_info.value.status_code == 400


def test_extract_empty_file_raises_400() -> None:
    with pytest.raises(ResumeFileError) as exc_info:
        extract_resume_text("empty.pdf", b"")
    assert exc_info.value.status_code == 400


def test_extract_unsupported_extension_raises_415() -> None:
    with pytest.raises(ResumeFileError) as exc_info:
        extract_resume_text("notes.txt", b"hello world")
    assert exc_info.value.status_code == 415


def test_extract_valid_docx() -> None:
    docx_bytes = _make_docx_bytes(SAMPLE_RESUME.splitlines())
    result = extract_resume_text("resume.docx", docx_bytes)
    assert result.file_type == "docx"
    assert "Aarav Sharma" in result.text
    assert "FastAPI" in result.text


def test_extract_docx_rejects_doctype_xml() -> None:
    docx_bytes = _make_docx_bytes(["Hello"], include_doctype=True)
    with pytest.raises(ResumeFileError) as exc_info:
        extract_resume_text("unsafe.docx", docx_bytes)
    assert exc_info.value.status_code == 400


def test_parse_resume_extracts_sections_without_inventing() -> None:
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert parsed.candidate_name == "Aarav Sharma"
    assert parsed.email == "aarav.sharma@example.com"
    assert parsed.phone is not None
    assert len(parsed.education) >= 1
    assert len(parsed.experience) >= 1
    assert len(parsed.internships) >= 1
    assert len(parsed.projects) >= 1
    assert len(parsed.certifications) >= 1
    assert "Python" in parsed.skills
    assert "PostgreSQL" in parsed.skills
    assert "Programming Languages" in parsed.categorized_skills


def test_parse_minimal_resume_leaves_missing_fields_empty() -> None:
    parsed = parse_resume_text("Python SQL")
    assert parsed.candidate_name is None
    assert parsed.email is None
    assert parsed.phone is None
    assert parsed.education == []
    assert parsed.projects == []


def test_skill_extraction_handles_aliases_and_avoids_false_go_match() -> None:
    text = "I want to go to the store. Skills: genai, sklearn, node js, C++, postgres."
    skills, categorized = extract_and_categorize_skills(text)
    assert "Generative AI" in skills
    assert "Scikit-learn" in skills
    assert "Node.js" in skills
    assert "C++" in skills
    assert "PostgreSQL" in skills
    assert "Go" not in skills
    assert "Generative AI & RAG" in categorized


def test_categorize_skill_list_deduplicates_and_normalizes() -> None:
    skills, categorized = categorize_skill_list(["python", "Python3", "sklearn", "CustomTool"])
    assert skills == ["Python", "Scikit-learn", "CustomTool"]
    assert "Other Skills" in categorized


def test_skill_coverage_formula() -> None:
    assert calculate_skill_coverage(0, 7) == 0.0
    assert calculate_skill_coverage(4, 8) == 50.0
    assert calculate_skill_coverage(6, 6) == 100.0
    assert calculate_skill_coverage(3, 0) == 0.0


def test_recommend_roles_ranks_backend_developer_high() -> None:
    recs = recommend_roles(
        skills=["Python", "REST API", "SQL", "Git", "Docker", "Unit Testing", "PostgreSQL"],
        education=["B.Tech Computer Science"],
        experience=["Backend Developer building REST APIs"],
        top_k=3,
    )
    assert len(recs) == 3
    assert recs[0].role_id == "backend_developer"
    assert recs[0].skill_coverage_percent == 100.0
    assert recs[0].missing_skills == []
