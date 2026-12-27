"""Resume upload, parsing, rule-based analysis, RAG retrieval, and optional Gemini AI insights."""

from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import settings
from app.models.schemas import ResumeAnalyzeResponse
from app.services.file_extractor import ResumeFileError, extract_resume_text
from app.services.gemini_service import GeminiServiceError, get_gemini_service
from app.services.job_matcher import recommend_roles
from app.services.rag_service import get_rag_service
from app.services.resume_parser import parse_resume_text
from app.services.skill_analyzer import analyze_resume_feedback

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/resume", tags=["Resume"])


def _build_privacy_notice(gemini_used: bool) -> str:
    base = (
        "Your resume is processed in memory and is not saved permanently or added to the shared ChromaDB knowledge base."
    )
    if gemini_used:
        return (
            f"{base} Structured resume facts (skills, education, experience, projects — excluding email/phone) "
            "were sent to the Google Gemini API to generate AI insights and your learning roadmap."
        )
    return (
        f"{base} This analysis ran locally using rule-based parsing"
        " and ChromaDB retrieval (no resume data was sent to external AI APIs for this request)."
    )


@router.post("/analyze", response_model=ResumeAnalyzeResponse)
async def analyze_resume(file: UploadFile = File(...)) -> ResumeAnalyzeResponse:
    """Upload a PDF or DOCX resume, extract facts, analyze skills, retrieve RAG context, and optionally call Gemini."""
    filename = (file.filename or "").strip()
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename. Please upload a PDF or DOCX file.")

    try:
        file_bytes = await file.read(settings.MAX_UPLOAD_SIZE_BYTES + 1)
    finally:
        await file.close()

    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum allowed upload size is {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        extracted = extract_resume_text(filename=filename, file_bytes=file_bytes)
    except ResumeFileError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    parsed = parse_resume_text(extracted.text)
    recommendations = recommend_roles(
        skills=parsed.skills,
        education=parsed.education,
        experience=parsed.experience + parsed.internships,
        top_k=5,
    )
    analysis = analyze_resume_feedback(parsed_resume=parsed, recommendations=recommendations)

    # Phase 3: Optional ChromaDB RAG enrichment.
    rag_matches = []
    rag_chunks = []
    rag_sources: list[str] = []
    rag_used = False
    try:
        rag_service = get_rag_service()
        if rag_service.get_status().rag_ready:
            rag_matches = rag_service.retrieve_for_resume(parsed_resume=parsed, top_k=3)
            rag_sources = sorted({match.source for match in rag_matches})
            rag_used = bool(rag_matches)
            top_role_name = recommendations[0].role_name if recommendations else ""
            rag_query = f"{top_role_name} skills roadmap responsibilities " + ", ".join(parsed.skills[:12])
            rag_chunks = rag_service.retrieve_chunks(query=rag_query, top_k=3)
    except Exception as exc:
        logger.warning("Optional RAG enrichment skipped due to error: %s", exc)

    # Phase 4: Optional Google Gemini AI insights & learning roadmap (never fails upload on error).
    ai_insights = None
    ai_roadmap = None
    gemini_service = get_gemini_service()
    gemini_status = gemini_service.get_status()
    ai_status = "not_configured"
    ai_message = gemini_status.message
    gemini_used = False

    if gemini_service.is_ready:
        try:
            ai_insights = gemini_service.analyze_resume(
                parsed_resume=parsed,
                top_roles=recommendations,
                rag_chunks=rag_chunks,
            )
            if recommendations:
                top_role = recommendations[0]
                ai_roadmap = gemini_service.generate_learning_roadmap(
                    target_role=top_role.role_name,
                    current_skills=parsed.skills,
                    missing_skills=top_role.missing_skills,
                    rag_chunks=rag_chunks,
                )
            ai_status = "generated"
            ai_message = f"AI insights generated via Gemini ({gemini_status.configured_model or 'configured client'})."
            gemini_used = True
        except GeminiServiceError as exc:
            ai_status = "error_fallback"
            ai_message = f"{exc.message} Showing local rule-based / RAG results instead."
            logger.warning("Gemini resume analysis fallback triggered: %s", exc.message)

    if gemini_used and rag_used:
        mode = "rag_plus_gemini"
    elif gemini_used:
        mode = "gemini"
    elif rag_used:
        mode = "rule_based_plus_rag"
    else:
        mode = "rule_based"

    return ResumeAnalyzeResponse(
        filename=filename,
        file_type=extracted.file_type,
        extracted_char_count=len(extracted.text),
        page_count=extracted.page_count,
        parsed_resume=parsed,
        analysis=analysis,
        recommendations=recommendations,
        rag_matches=rag_matches,
        rag_sources=rag_sources,
        rag_retrieval_used=rag_used,
        ai_insights=ai_insights,
        ai_learning_roadmap=ai_roadmap,
        ai_status=ai_status,
        ai_message=ai_message,
        privacy_notice=_build_privacy_notice(gemini_used),
        analysis_mode=mode,
    )
