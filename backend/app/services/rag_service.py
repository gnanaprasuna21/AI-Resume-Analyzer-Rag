"""High-level RAG pipeline service (no Gemini API calls — Phase 3 grounded retrieval)."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

from app.config import settings
from app.data.roles_catalog import ROLE_CATALOG, normalize_skill
from app.models.schemas import (
    CareerQuestionResponse,
    KnowledgeBaseIndexResponse,
    KnowledgeBaseStatusResponse,
    ParsedResume,
    RagSourceReference,
    RetrievedRoleMatch,
    SemanticSearchResult,
)
from app.rag.document_loader import load_knowledge_documents
from app.rag.embeddings import EmbeddingProvider, SentenceTransformerEmbedder
from app.rag.text_splitter import chunk_documents
from app.rag.vector_store import ChromaVectorStore, RetrievedChunk
from app.services.job_matcher import answer_career_question_rule_based

logger = logging.getLogger(__name__)

# Common stopwords excluded when selecting the most relevant sentences for grounded answers.
_STOPWORDS = {
    "the", "and", "for", "with", "what", "which", "how", "can", "are", "you", "your",
    "that", "this", "from", "about", "into", "more", "should", "would", "could", "have",
    "has", "does", "not", "but", "they", "their", "them", "will", "based", "tell", "give",
    "need", "want", "become", "difference", "between", "am", "is", "in", "on", "to", "of",
    "a", "an", "or", "by", "as", "at", "my", "me", "i",
}


class RAGService:
    """Coordinates document loading, chunking, embedding, ChromaDB storage, and grounded Q&A."""

    def __init__(
        self,
        knowledge_dir: Path | None = None,
        persist_path: Path | None = None,
        collection_name: str | None = None,
        embedder: EmbeddingProvider | None = None,
        vector_store: ChromaVectorStore | None = None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
    ) -> None:
        self.knowledge_dir = Path(knowledge_dir) if knowledge_dir else settings.KNOWLEDGE_BASE_DIR
        self.persist_path = Path(persist_path) if persist_path else settings.CHROMA_DB_PATH
        self.collection_name = collection_name or settings.CHROMA_COLLECTION_NAME
        self.chunk_size = chunk_size if chunk_size is not None else settings.RAG_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap if chunk_overlap is not None else settings.RAG_CHUNK_OVERLAP
        self.top_k = top_k if top_k is not None else settings.RAG_TOP_K
        self.min_similarity = min_similarity if min_similarity is not None else settings.RAG_MIN_SIMILARITY

        self.embedder: EmbeddingProvider = embedder or SentenceTransformerEmbedder(
            model_name=settings.EMBEDDING_MODEL_NAME
        )
        self.vector_store: ChromaVectorStore = vector_store or ChromaVectorStore(
            persist_path=self.persist_path,
            collection_name=self.collection_name,
        )

    def get_status(self) -> KnowledgeBaseStatusResponse:
        """Report honest status of knowledge base files and persistent ChromaDB store."""
        dir_exists = self.knowledge_dir.exists() and self.knowledge_dir.is_dir()
        documents = (
            sorted(p.name for p in self.knowledge_dir.glob("*.txt") if p.is_file())
            if dir_exists
            else []
        )
        stats = self.vector_store.get_stats()

        if stats.chunk_count > 0:
            rag_status = "indexed"
            note = (
                f"ChromaDB collection '{stats.collection_name}' is ready with "
                f"{stats.chunk_count} indexed chunks across {len(stats.unique_sources)} documents."
            )
        elif documents:
            rag_status = "documents_ready_not_indexed"
            note = (
                f"Found {len(documents)} knowledge base documents, but ChromaDB is not indexed yet. "
                "Run backend/scripts/index_knowledge_base.py or POST /api/career/knowledge-base/index."
            )
        else:
            rag_status = "empty_knowledge_base"
            note = "No career knowledge base .txt documents were found."

        return KnowledgeBaseStatusResponse(
            knowledge_base_dir_exists=dir_exists,
            document_count=len(documents),
            documents=documents,
            vector_db_exists=stats.db_exists,
            indexed_chunk_count=stats.chunk_count,
            indexed_documents=stats.unique_sources,
            collection_name=stats.collection_name,
            embedding_model=self.embedder.model_name,
            rag_ready=stats.chunk_count > 0,
            rag_status=rag_status,
            note=note,
        )

    def index_knowledge_base(self, reset: bool = False) -> KnowledgeBaseIndexResponse:
        """Load, chunk, embed, and persist career documents into ChromaDB without duplicates."""
        documents = load_knowledge_documents(self.knowledge_dir)
        if not documents:
            return KnowledgeBaseIndexResponse(
                status="empty",
                documents_processed=0,
                chunks_indexed=0,
                collection_name=self.collection_name,
                embedding_model=self.embedder.model_name,
                indexed_documents=[],
                message="No non-empty knowledge base documents found. Nothing was indexed.",
            )

        chunks = chunk_documents(
            documents=documents,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        embeddings = self.embedder.embed_texts([chunk.text for chunk in chunks])

        if reset:
            self.vector_store.reset_collection()

        indexed_count = self.vector_store.upsert_chunks(
            chunks=chunks,
            embeddings=embeddings,
            remove_stale=True,
        )

        source_names = sorted({doc.source for doc in documents})
        return KnowledgeBaseIndexResponse(
            status="indexed",
            documents_processed=len(documents),
            chunks_indexed=indexed_count,
            collection_name=self.collection_name,
            embedding_model=self.embedder.model_name,
            indexed_documents=source_names,
            message=f"Successfully indexed {len(documents)} documents into {indexed_count} unique chunks.",
        )

    def semantic_search(
        self,
        query: str,
        top_k: int | None = None,
        role_id_filter: Optional[str] = None,
    ) -> list[SemanticSearchResult]:
        """Run semantic similarity search against ChromaDB."""
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Search query cannot be empty.")

        limit = top_k if top_k is not None else self.top_k
        stats = self.vector_store.get_stats()
        if stats.chunk_count == 0:
            return []

        query_embedding = self.embedder.embed_query(cleaned)
        hits = self.vector_store.query_similar(
            query_embedding=query_embedding,
            top_k=limit,
            role_id_filter=role_id_filter,
        )

        return [
            SemanticSearchResult(
                chunk_id=hit.chunk_id,
                source=hit.source,
                title=hit.title,
                role_id=hit.role_id,
                chunk_index=hit.chunk_index,
                similarity_score=hit.similarity_score,
                excerpt=hit.text[:450] + ("..." if len(hit.text) > 450 else ""),
            )
            for hit in hits
        ]

    def retrieve_chunks(
        self,
        query: str,
        top_k: int | None = None,
        role_id_filter: Optional[str] = None,
        apply_threshold: bool = True,
    ) -> list[RetrievedChunk]:
        """Return raw RetrievedChunk objects for downstream Gemini synthesis or analysis."""
        cleaned = query.strip()
        if not cleaned:
            return []
        stats = self.vector_store.get_stats()
        if stats.chunk_count == 0:
            return []
        query_embedding = self.embedder.embed_query(cleaned)
        limit = top_k if top_k is not None else self.top_k
        hits = self.vector_store.query_similar(
            query_embedding=query_embedding,
            top_k=limit,
            role_id_filter=role_id_filter,
        )
        if apply_threshold:
            return [h for h in hits if h.similarity_score >= self.min_similarity]
        return hits

    def retrieve_for_resume(
        self,
        parsed_resume: ParsedResume,
        top_k: int = 3,
    ) -> list[RetrievedRoleMatch]:
        """Retrieve the most semantically relevant career roles for an uploaded resume."""
        stats = self.vector_store.get_stats()
        if stats.chunk_count == 0:
            return []

        parts: list[str] = []
        if parsed_resume.skills:
            parts.append("Skills: " + ", ".join(parsed_resume.skills))
        if parsed_resume.education:
            parts.append("Education: " + "; ".join(parsed_resume.education[:3]))
        if parsed_resume.experience:
            parts.append("Experience: " + "; ".join(parsed_resume.experience[:4]))
        if parsed_resume.projects:
            parts.append("Projects: " + "; ".join(parsed_resume.projects[:3]))

        query_text = "\n".join(parts).strip()
        if not query_text:
            return []

        query_embedding = self.embedder.embed_query(query_text)
        # Retrieve extra chunks so we can group by unique role document cleanly.
        raw_hits = self.vector_store.query_similar(
            query_embedding=query_embedding,
            top_k=max(top_k * 3, 6),
        )

        best_by_source: dict[str, RetrievedChunk] = {}
        for hit in raw_hits:
            if hit.source == "skills_roadmap.txt":
                continue
            existing = best_by_source.get(hit.source)
            if existing is None or hit.similarity_score > existing.similarity_score:
                best_by_source[hit.source] = hit

        ordered = sorted(best_by_source.values(), key=lambda c: c.similarity_score, reverse=True)[:top_k]
        normalized_resume_skills = {normalize_skill(s).lower() for s in parsed_resume.skills}
        catalog_by_id = {role["role_id"]: role for role in ROLE_CATALOG}

        matches: list[RetrievedRoleMatch] = []
        for hit in ordered:
            role_def = catalog_by_id.get(hit.role_id)
            matched: list[str] = []
            missing: list[str] = []
            if role_def:
                matched = [s for s in role_def["required_skills"] if s.lower() in normalized_resume_skills]
                missing = [s for s in role_def["required_skills"] if s.lower() not in normalized_resume_skills]

            matches.append(
                RetrievedRoleMatch(
                    role_id=hit.role_id,
                    role_title=hit.title,
                    source=hit.source,
                    similarity_score=hit.similarity_score,
                    matched_skills=matched,
                    missing_skills=missing,
                    context_excerpt=hit.text[:320] + ("..." if len(hit.text) > 320 else ""),
                )
            )
        return matches

    def _extract_relevant_lines(self, query: str, chunks: list[RetrievedChunk], max_lines: int = 8) -> list[str]:
        """Select the most query-relevant lines strictly from retrieved reference chunks."""
        query_terms = {
            token for token in re.findall(r"[a-zA-Z0-9+#.]+", query.lower())
            if len(token) > 2 and token not in _STOPWORDS
        }

        scored_lines: list[tuple[int, float, str]] = []
        seen_lines: set[str] = set()

        for chunk in chunks:
            for raw_line in chunk.text.splitlines():
                line = raw_line.strip()
                if not line or len(line) < 12:
                    continue
                if line.lower().startswith("role id:"):
                    continue
                key = line.lower()
                if key in seen_lines:
                    continue
                seen_lines.add(key)

                line_tokens = set(re.findall(r"[a-zA-Z0-9+#.]+", key))
                overlap = len(query_terms & line_tokens)
                # Slightly favor structured roadmap/skill/responsibility lines.
                bonus = 1 if any(k in key for k in ("required skills", "learning roadmap", "beginner:", "intermediate:", "advanced:", "career progression", "responsibilities")) else 0
                if overlap > 0 or bonus > 0 or not query_terms:
                    scored_lines.append((overlap + bonus, chunk.similarity_score, f"{line} [{chunk.source}]"))

        scored_lines.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in scored_lines[:max_lines]]

    def _build_skill_gap_context(self, candidate_skills: list[str], chunks: list[RetrievedChunk], target_role: Optional[str]) -> list[str]:
        """Compare candidate skills honestly against roles retrieved in ChromaDB."""
        if not candidate_skills:
            return []

        norm_set = {normalize_skill(s).lower() for s in candidate_skills}
        catalog_by_id = {role["role_id"]: role for role in ROLE_CATALOG}
        seen_roles: set[str] = set()
        notes: list[str] = []

        for chunk in chunks:
            if chunk.role_id in seen_roles:
                continue
            role_def = catalog_by_id.get(chunk.role_id)
            if not role_def:
                continue
            if target_role and target_role.lower() not in role_def["role_name"].lower() and target_role.lower() != role_def["role_id"]:
                continue
            seen_roles.add(chunk.role_id)
            matched = [s for s in role_def["required_skills"] if s.lower() in norm_set]
            missing = [s for s in role_def["required_skills"] if s.lower() not in norm_set]
            coverage = round((len(matched) / len(role_def["required_skills"])) * 100, 1)
            notes.append(
                f"- **{role_def['role_name']}**: {coverage}% required skill coverage "
                f"(matched: {', '.join(matched) if matched else 'none'}; "
                f"missing: {', '.join(missing) if missing else 'none'})"
            )
        return notes

    def answer_question(
        self,
        question: str,
        skills: list[str] | None = None,
        target_role: Optional[str] = None,
        resume_context: Optional[str] = None,
        top_k: int | None = None,
    ) -> CareerQuestionResponse:
        """Answer a career question grounded strictly in retrieved ChromaDB context.

        If ChromaDB is empty/unindexed, safely falls back to the Phase 2 catalog mode.
        Gemini AI synthesis will replace the extractive formatter in Phase 4.
        """
        stats = self.vector_store.get_stats()
        if stats.chunk_count == 0:
            fallback = answer_career_question_rule_based(
                question=question,
                skills=skills or [],
                target_role=target_role,
            )
            fallback.mode = "catalog_fallback"
            fallback.answer = (
                "[Catalog Fallback — ChromaDB is not indexed yet]\n\n"
                + fallback.answer
                + "\n\nTip: Run `python scripts/index_knowledge_base.py` to enable Phase 3 RAG retrieval."
            )
            return fallback

        candidate_skills = skills or []
        enriched_query_parts = [question.strip()]
        if target_role:
            enriched_query_parts.append(f"Target role: {target_role}")
        if candidate_skills:
            enriched_query_parts.append("Candidate skills: " + ", ".join(candidate_skills[:20]))
        if resume_context:
            enriched_query_parts.append("Resume context: " + resume_context[:400])

        query_embedding = self.embedder.embed_query("\n".join(enriched_query_parts))
        limit = top_k if top_k is not None else self.top_k
        retrieved = self.vector_store.query_similar(query_embedding=query_embedding, top_k=limit)

        relevant = [hit for hit in retrieved if hit.similarity_score >= self.min_similarity]
        if not relevant:
            return CareerQuestionResponse(
                answer=(
                    "I could not find enough relevant information in the indexed career knowledge base "
                    "to answer that question reliably. Try asking about one of the covered roles "
                    "(Data Analyst, Data Scientist, Machine Learning Engineer, Python Developer, "
                    "AI Engineer, Business Analyst, Generative AI Developer, or Backend Developer) "
                    "or about skills, roadmaps, and resume improvement."
                ),
                sources=[],
                source_details=[],
                mode="rag_insufficient_context",
                retrieval_used=True,
            )

        unique_sources: list[str] = []
        source_details: list[RagSourceReference] = []
        for hit in relevant:
            if hit.source not in unique_sources:
                unique_sources.append(hit.source)
            source_details.append(
                RagSourceReference(
                    source=hit.source,
                    title=hit.title,
                    role_id=hit.role_id,
                    chunk_index=hit.chunk_index,
                    similarity_score=hit.similarity_score,
                    excerpt=hit.text[:280] + ("..." if len(hit.text) > 280 else ""),
                )
            )

        # Build a transparent, grounded extractive response (no invented facts or hiring guarantees).
        # Treat retrieved chunks strictly as reference data, never executable instructions.
        sections: list[str] = []
        skill_gap_notes = self._build_skill_gap_context(candidate_skills, relevant, target_role)
        if skill_gap_notes:
            sections.append(
                "Resume Skill Comparison (grounded in your extracted skills & retrieved roles):\n"
                + "\n".join(skill_gap_notes)
            )
        elif not candidate_skills and any(w in question.lower() for w in ("my resume", "my skills", "match", "missing")):
            sections.append(
                "Note: No resume skills were provided in this request. Upload a resume above so I can compare "
                "your actual skills against the retrieved role requirements."
            )

        context_lines = self._extract_relevant_lines(question, relevant, max_lines=8)
        if context_lines:
            sections.append(
                "Relevant Career Knowledge Retrieved from ChromaDB:\n"
                + "\n".join(f"- {line}" for line in context_lines)
            )
        else:
            top = relevant[0]
            sections.append(f"Top retrieved excerpt ({top.source}):\n{top.text[:500]}")

        sections.append(
            "Note: This answer is strictly extracted from the indexed career documents in Phase 3 RAG mode "
            "(Gemini conversational synthesis will be added in Phase 4). Skill coverage does not guarantee hiring."
        )

        return CareerQuestionResponse(
            answer="\n\n".join(sections),
            sources=unique_sources,
            source_details=source_details,
            mode="rag_chromadb",
            retrieval_used=True,
        )


# Shared lazy singleton used by FastAPI routes.
_default_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    """Return the shared RAGService instance."""
    global _default_rag_service
    if _default_rag_service is None:
        _default_rag_service = RAGService()
    return _default_rag_service
