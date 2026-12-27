"""Career roles, recommendations, RAG search, Gemini-powered Q&A, roadmaps, and status endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.data.roles_catalog import ROLE_CATALOG
from app.models.schemas import (
    CareerQuestionRequest,
    CareerQuestionResponse,
    CareerRecommendRequest,
    CareerRecommendResponse,
    GeminiLearningRoadmap,
    GeminiStatusResponse,
    KnowledgeBaseIndexRequest,
    KnowledgeBaseIndexResponse,
    KnowledgeBaseStatusResponse,
    RagSourceReference,
    RoadmapRequest,
    RoadmapResponse,
    RolesListResponse,
    RoleSummary,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.services.gemini_service import GeminiServiceError, get_gemini_service
from app.services.job_matcher import recommend_roles
from app.services.rag_service import get_rag_service
from app.services.skill_analyzer import categorize_skill_list

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/career", tags=["Career, RAG & Gemini"])


@router.get("/roles", response_model=RolesListResponse)
def list_roles() -> RolesListResponse:
    """List all supported career roles and their required/preferred skills."""
    summaries = [
        RoleSummary(
            role_id=role["role_id"],
            role_name=role["role_name"],
            description=role["description"],
            required_skills=role["required_skills"],
            preferred_skills=role["preferred_skills"],
        )
        for role in ROLE_CATALOG
    ]
    return RolesListResponse(roles=summaries, total_roles=len(summaries))


@router.post("/recommend", response_model=CareerRecommendResponse)
def get_career_recommendations(payload: CareerRecommendRequest) -> CareerRecommendResponse:
    """Recommend career roles using a transparent deterministic skill coverage formula."""
    normalized_skills, _ = categorize_skill_list(payload.skills)
    recommendations = recommend_roles(
        skills=normalized_skills,
        education=payload.education,
        experience=payload.experience,
        top_k=payload.top_k,
    )
    return CareerRecommendResponse(
        recommendations=recommendations,
        formula="Skill Coverage (%) = (Matched Required Skills / Total Required Skills) * 100",
        note="Skill coverage measures overlap with listed role requirements, not probability of getting hired.",
        analysis_mode="rule_based",
    )


@router.post("/ask", response_model=CareerQuestionResponse)
def ask_career_question(payload: CareerQuestionRequest) -> CareerQuestionResponse:
    """Answer career questions using ChromaDB RAG + Google Gemini (with clean fallbacks).

    Priority:
    1. If ChromaDB has relevant chunks AND Gemini is ready -> RAG + Gemini (`rag_gemini`).
    2. If ChromaDB has chunks but Gemini isn't configured/errors -> Phase 3 grounded RAG (`rag_chromadb`).
    3. If ChromaDB isn't indexed yet -> Phase 2 catalog fallback (`catalog_fallback`).
    """
    normalized_skills, _ = categorize_skill_list(payload.skills)
    rag_service = get_rag_service()
    gemini_service = get_gemini_service()

    try:
        rag_status = rag_service.get_status()
        if rag_status.rag_ready and gemini_service.is_ready:
            query_parts = [payload.question.strip()]
            if payload.target_role:
                query_parts.append(f"Target role: {payload.target_role}")
            if normalized_skills:
                query_parts.append("Skills: " + ", ".join(normalized_skills[:20]))
            chunks = rag_service.retrieve_chunks(
                query="\n".join(query_parts),
                top_k=payload.top_k,
            )
            if not chunks:
                return CareerQuestionResponse(
                    answer=(
                        "I could not find enough relevant information in the indexed career knowledge base "
                        "to answer that question reliably. Try asking about one of the covered career roles, "
                        "skills, learning roadmaps, or resume improvement."
                    ),
                    sources=[],
                    source_details=[],
                    mode="rag_insufficient_context",
                    retrieval_used=True,
                )

            try:
                answer_text, sources = gemini_service.answer_career_question(
                    question=payload.question,
                    rag_chunks=chunks,
                    candidate_skills=normalized_skills,
                    target_role=payload.target_role,
                    resume_context=payload.resume_context,
                )
                details = [
                    RagSourceReference(
                        source=c.source,
                        title=c.title,
                        role_id=c.role_id,
                        chunk_index=c.chunk_index,
                        similarity_score=c.similarity_score,
                        excerpt=c.text[:280] + ("..." if len(c.text) > 280 else ""),
                    )
                    for c in chunks
                ]
                return CareerQuestionResponse(
                    answer=answer_text,
                    sources=sources,
                    source_details=details,
                    mode="rag_gemini",
                    retrieval_used=True,
                )
            except GeminiServiceError as exc:
                logger.warning("Gemini Q&A failed, falling back to Phase 3 extractive RAG: %s", exc.message)

        return rag_service.answer_question(
            question=payload.question,
            skills=normalized_skills,
            target_role=payload.target_role,
            resume_context=payload.resume_context,
            top_k=payload.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.warning("RAG ask error: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/roadmap", response_model=RoadmapResponse)
def generate_career_roadmap(payload: RoadmapRequest) -> RoadmapResponse:
    """Generate a personalized learning roadmap using RAG context + Gemini (with honest fallback)."""
    normalized_skills, _ = categorize_skill_list(payload.skills)
    rag_service = get_rag_service()
    gemini_service = get_gemini_service()

    rag_chunks = []
    rag_sources: list[str] = []
    if rag_service.get_status().rag_ready:
        rag_chunks = rag_service.retrieve_chunks(
            query=f"{payload.target_role} learning roadmap beginner intermediate advanced tools projects",
            top_k=3,
        )
        rag_sources = sorted({c.source for c in rag_chunks})

    if gemini_service.is_ready:
        try:
            roadmap = gemini_service.generate_learning_roadmap(
                target_role=payload.target_role,
                current_skills=normalized_skills,
                missing_skills=payload.missing_skills,
                rag_chunks=rag_chunks,
            )
            return RoadmapResponse(
                roadmap=roadmap,
                mode="gemini_rag" if rag_chunks else "gemini",
                note="Generated using Google Gemini grounded in retrieved career documents.",
            )
        except GeminiServiceError as exc:
            logger.warning("Gemini roadmap fallback triggered: %s", exc.message)

    # Deterministic fallback when Gemini isn't configured or fails.
    role_match = next(
        (
            r for r in ROLE_CATALOG
            if r["role_name"].lower() == payload.target_role.strip().lower()
            or r["role_id"] == payload.target_role.strip().lower().replace(" ", "_")
        ),
        None,
    )
    if role_match:
        norm_set = {s.lower() for s in normalized_skills}
        missing = payload.missing_skills or [s for s in role_match["required_skills"] if s.lower() not in norm_set]
        fallback = GeminiLearningRoadmap(
            target_role=role_match["role_name"],
            beginner_skills=missing[:3],
            intermediate_skills=missing[3:],
            advanced_skills=role_match["preferred_skills"][:4],
            recommended_tools=role_match["preferred_skills"][:5],
            project_ideas=role_match["next_steps"],
            suggested_learning_order=missing + role_match["preferred_skills"][:3],
            sources=rag_sources or ["roles_catalog (Phase 2 fallback)"],
        )
    else:
        fallback = GeminiLearningRoadmap(
            target_role=payload.target_role,
            beginner_skills=payload.missing_skills[:3],
            intermediate_skills=payload.missing_skills[3:],
            suggested_learning_order=payload.missing_skills,
            sources=rag_sources or [],
        )

    return RoadmapResponse(
        roadmap=fallback,
        mode="rule_based_fallback",
        note=gemini_service.get_status().message,
    )


@router.get("/gemini/status", response_model=GeminiStatusResponse)
def gemini_status() -> GeminiStatusResponse:
    """Return safe Gemini API configuration status (never exposes API keys)."""
    return get_gemini_service().get_status()


@router.post("/search", response_model=SemanticSearchResponse)
def semantic_search_knowledge_base(payload: SemanticSearchRequest) -> SemanticSearchResponse:
    """Search the persistent ChromaDB career knowledge base semantically."""
    rag_service = get_rag_service()
    status = rag_service.get_status()
    if not status.rag_ready:
        return SemanticSearchResponse(
            query=payload.query,
            results=[],
            total_results=0,
            rag_ready=False,
            note="ChromaDB is not indexed yet. Run scripts/index_knowledge_base.py or POST /api/career/knowledge-base/index first.",
        )

    try:
        results = rag_service.semantic_search(
            query=payload.query,
            top_k=payload.top_k,
            role_id_filter=payload.role_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return SemanticSearchResponse(
        query=payload.query,
        results=results,
        total_results=len(results),
        rag_ready=True,
        note=f"Returned {len(results)} semantically similar chunks from ChromaDB.",
    )


@router.get("/knowledge-base/status", response_model=KnowledgeBaseStatusResponse)
def knowledge_base_status() -> KnowledgeBaseStatusResponse:
    """Report the current status of the RAG knowledge base files and ChromaDB collection."""
    return get_rag_service().get_status()


@router.post("/knowledge-base/index", response_model=KnowledgeBaseIndexResponse)
def index_knowledge_base(payload: KnowledgeBaseIndexRequest | None = None) -> KnowledgeBaseIndexResponse:
    """Index (or safely re-index) career knowledge base documents into persistent ChromaDB."""
    reset = payload.reset if payload is not None else False
    rag_service = get_rag_service()
    try:
        return rag_service.index_knowledge_base(reset=reset)
    except RuntimeError as exc:
        logger.warning("Knowledge base indexing runtime error: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
