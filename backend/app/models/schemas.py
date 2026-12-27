"""Pydantic request and response schemas for the REST API."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    phase: str
    version: str
    gemini_configured: bool
    gemini_model_configured: bool = False
    gemini_ready: bool = False
    supported_upload_formats: list[str]


class ParsedResume(BaseModel):
    """Structured facts extracted directly from the uploaded resume."""

    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    internships: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    categorized_skills: dict[str, list[str]] = Field(default_factory=dict)


class ResumeAnalysisFeedback(BaseModel):
    """Deterministic rule-based analysis separated from extracted facts."""

    summary: str
    strengths: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    missing_or_unclear_sections: list[str] = Field(default_factory=list)
    analysis_mode: str = "rule_based"


class RoleRecommendation(BaseModel):
    """Career role match using a transparent skill coverage formula."""

    role_id: str
    role_name: str
    description: str
    skill_coverage_percent: float = Field(
        ...,
        ge=0,
        le=100,
        description="Deterministic formula: (matched required skills / total required skills) * 100",
    )
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    matched_preferred_skills: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    suitability_explanation: str
    education_alignment: str
    experience_alignment: str


class RagSourceReference(BaseModel):
    """Metadata and excerpt for a retrieved knowledge base chunk."""

    source: str
    title: str
    role_id: str
    chunk_index: int
    similarity_score: float = Field(..., ge=0, le=1)
    excerpt: str


class RetrievedRoleMatch(BaseModel):
    """Semantic role match retrieved from ChromaDB for an uploaded resume."""

    role_id: str
    role_title: str
    source: str
    similarity_score: float = Field(..., ge=0, le=1)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    context_excerpt: str


class GeminiResumeInsights(BaseModel):
    """Structured AI-generated insights from Gemini (clearly separated from extracted facts)."""

    summary: str
    technical_skills_highlights: list[str] = Field(default_factory=list)
    soft_skills_with_evidence: list[str] = Field(default_factory=list)
    education_summary: str
    experience_summary: str
    strong_points: list[str] = Field(default_factory=list)
    areas_for_improvement: list[str] = Field(default_factory=list)
    missing_or_unclear_information: list[str] = Field(default_factory=list)


class GeminiLearningRoadmap(BaseModel):
    """Structured learning roadmap grounded in retrieved career knowledge."""

    target_role: str
    beginner_skills: list[str] = Field(default_factory=list)
    intermediate_skills: list[str] = Field(default_factory=list)
    advanced_skills: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    project_ideas: list[str] = Field(default_factory=list)
    suggested_learning_order: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class GeminiStatusResponse(BaseModel):
    """Safe configuration status for Gemini (never exposes API keys)."""

    gemini_key_configured: bool
    gemini_model_configured: bool
    gemini_ready: bool
    configured_model: Optional[str] = None
    message: str


class RoadmapRequest(BaseModel):
    """Request body for POST /api/career/roadmap."""

    target_role: str = Field(..., min_length=2, max_length=100)
    skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)


class RoadmapResponse(BaseModel):
    roadmap: GeminiLearningRoadmap
    mode: str
    note: str


class ResumeAnalyzeResponse(BaseModel):
    """Full response returned by POST /api/resume/analyze."""

    filename: str
    file_type: str
    extracted_char_count: int
    page_count: Optional[int] = None
    parsed_resume: ParsedResume
    analysis: ResumeAnalysisFeedback
    recommendations: list[RoleRecommendation]
    rag_matches: list[RetrievedRoleMatch] = Field(default_factory=list)
    rag_sources: list[str] = Field(default_factory=list)
    rag_retrieval_used: bool = False
    ai_insights: Optional[GeminiResumeInsights] = None
    ai_learning_roadmap: Optional[GeminiLearningRoadmap] = None
    ai_status: str = "not_configured"
    ai_message: Optional[str] = None
    privacy_notice: str
    analysis_mode: str = "rule_based"


class CareerRecommendRequest(BaseModel):
    """Request body for POST /api/career/recommend."""

    skills: list[str] = Field(default_factory=list, description="List of candidate skills.")
    education: list[str] = Field(default_factory=list, description="Education lines or degrees.")
    experience: list[str] = Field(default_factory=list, description="Work/internship lines.")
    top_k: int = Field(default=5, ge=1, le=7, description="Number of roles to return.")


class CareerRecommendResponse(BaseModel):
    recommendations: list[RoleRecommendation]
    formula: str
    note: str
    analysis_mode: str = "rule_based"


class CareerQuestionRequest(BaseModel):
    """Request body for POST /api/career/ask."""

    question: str = Field(..., min_length=3, max_length=1000)
    skills: list[str] = Field(default_factory=list)
    target_role: Optional[str] = Field(default=None, max_length=100)
    resume_context: Optional[str] = Field(default=None, max_length=1500)
    top_k: int = Field(default=4, ge=1, le=8)


class CareerQuestionResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)
    source_details: list[RagSourceReference] = Field(default_factory=list)
    mode: str
    retrieval_used: bool = False


class SemanticSearchRequest(BaseModel):
    """Request body for POST /api/career/search."""

    query: str = Field(..., min_length=2, max_length=500)
    top_k: int = Field(default=4, ge=1, le=10)
    role_id: Optional[str] = Field(default=None, max_length=60)


class SemanticSearchResult(BaseModel):
    chunk_id: str
    source: str
    title: str
    role_id: str
    chunk_index: int
    similarity_score: float = Field(..., ge=0, le=1)
    excerpt: str


class SemanticSearchResponse(BaseModel):
    query: str
    results: list[SemanticSearchResult] = Field(default_factory=list)
    total_results: int
    rag_ready: bool
    note: str


class KnowledgeBaseIndexRequest(BaseModel):
    reset: bool = Field(
        default=False,
        description="If true, deletes and recreates the ChromaDB collection before indexing.",
    )


class KnowledgeBaseIndexResponse(BaseModel):
    status: str
    documents_processed: int
    chunks_indexed: int
    collection_name: str
    embedding_model: str
    indexed_documents: list[str] = Field(default_factory=list)
    message: str


class RoleSummary(BaseModel):
    role_id: str
    role_name: str
    description: str
    required_skills: list[str]
    preferred_skills: list[str]


class RolesListResponse(BaseModel):
    roles: list[RoleSummary]
    total_roles: int


class KnowledgeBaseStatusResponse(BaseModel):
    knowledge_base_dir_exists: bool
    document_count: int
    documents: list[str] = Field(default_factory=list)
    vector_db_exists: bool
    indexed_chunk_count: int = 0
    indexed_documents: list[str] = Field(default_factory=list)
    collection_name: str = "career_knowledge_base"
    embedding_model: str = "all-MiniLM-L6-v2"
    rag_ready: bool = False
    rag_status: str
    note: str
