"""Persistent ChromaDB vector store manager with safe re-indexing and deduplication."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.rag.text_splitter import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetrievedChunk:
    """A single chunk returned from semantic similarity search."""

    chunk_id: str
    text: str
    source: str
    title: str
    role_id: str
    chunk_index: int
    distance: float
    similarity_score: float


@dataclass(frozen=True)
class VectorStoreStats:
    """Snapshot of the local ChromaDB collection state."""

    collection_name: str
    db_path: str
    db_exists: bool
    chunk_count: int
    unique_sources: list[str]


class ChromaVectorStore:
    """Manages a persistent local ChromaDB collection using cosine similarity."""

    def __init__(self, persist_path: Path, collection_name: str = "career_knowledge_base") -> None:
        self.persist_path = Path(persist_path).resolve()
        self.collection_name = collection_name
        self._client = None

    def _get_client(self):
        if self._client is None:
            import chromadb

            self.persist_path.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(self.persist_path))
        return self._client

    def _get_collection(self, create_if_missing: bool = True):
        client = self._get_client()
        if create_if_missing:
            return client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        existing_names = {c.name for c in client.list_collections()}
        if self.collection_name not in existing_names:
            return None
        return client.get_collection(name=self.collection_name)

    def reset_collection(self) -> None:
        """Delete and recreate the collection cleanly (used for full re-indexing)."""
        client = self._get_client()
        existing_names = {c.name for c in client.list_collections()}
        if self.collection_name in existing_names:
            client.delete_collection(name=self.collection_name)
            logger.info("Deleted existing ChromaDB collection: %s", self.collection_name)
        client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
        remove_stale: bool = True,
    ) -> int:
        """Idempotently upsert chunks into ChromaDB without creating duplicates.

        If remove_stale is True, removes previously indexed IDs that are no longer present
        in the current chunk batch (safe cleanup when a file is shortened or removed).
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings.")
        if not chunks:
            return 0

        collection = self._get_collection(create_if_missing=True)
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [chunk.to_metadata() for chunk in chunks]

        # Enforce uniqueness within the batch before sending to ChromaDB.
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk IDs detected in indexing batch.")

        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        if remove_stale:
            existing = collection.get(include=[])
            existing_ids = set(existing.get("ids", []))
            stale_ids = sorted(existing_ids - set(ids))
            if stale_ids:
                collection.delete(ids=stale_ids)
                logger.info("Removed %d stale chunks from %s", len(stale_ids), self.collection_name)

        logger.info("Upserted %d chunks into ChromaDB collection '%s'", len(chunks), self.collection_name)
        return len(chunks)

    def query_similar(
        self,
        query_embedding: list[float],
        top_k: int = 4,
        role_id_filter: Optional[str] = None,
    ) -> list[RetrievedChunk]:
        """Return the top_k most similar chunks ordered by descending cosine similarity."""
        if not self.persist_path.exists():
            return []

        collection = self._get_collection(create_if_missing=False)
        if collection is None:
            return []

        total_count = collection.count()
        if total_count == 0:
            return []

        effective_k = max(1, min(top_k, total_count))
        query_kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": effective_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if role_id_filter:
            query_kwargs["where"] = {"role_id": role_id_filter.lower()}

        raw = collection.query(**query_kwargs)
        ids = raw.get("ids", [[]])[0]
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        dists = raw.get("distances", [[]])[0]

        results: list[RetrievedChunk] = []
        for chunk_id, text, meta, distance in zip(ids, docs, metas, dists):
            safe_meta = meta or {}
            dist_val = float(distance)
            similarity = round(max(0.0, min(1.0, 1.0 - dist_val)), 4)
            results.append(
                RetrievedChunk(
                    chunk_id=str(chunk_id),
                    text=str(text),
                    source=str(safe_meta.get("source", "unknown")),
                    title=str(safe_meta.get("title", "Career Document")),
                    role_id=str(safe_meta.get("role_id", "unknown")),
                    chunk_index=int(safe_meta.get("chunk_index", 0)),
                    distance=round(dist_val, 4),
                    similarity_score=similarity,
                )
            )
        return results

    def get_stats(self) -> VectorStoreStats:
        """Inspect local ChromaDB state safely without creating empty DB folders unnecessarily."""
        if not self.persist_path.exists() or not any(self.persist_path.iterdir()):
            return VectorStoreStats(
                collection_name=self.collection_name,
                db_path=str(self.persist_path),
                db_exists=False,
                chunk_count=0,
                unique_sources=[],
            )

        try:
            collection = self._get_collection(create_if_missing=False)
            if collection is None:
                return VectorStoreStats(
                    collection_name=self.collection_name,
                    db_path=str(self.persist_path),
                    db_exists=True,
                    chunk_count=0,
                    unique_sources=[],
                )
            count = collection.count()
            unique_sources: list[str] = []
            if count > 0:
                data = collection.get(include=["metadatas"])
                sources_set = {
                    str(meta.get("source"))
                    for meta in (data.get("metadatas") or [])
                    if meta and meta.get("source")
                }
                unique_sources = sorted(sources_set)

            return VectorStoreStats(
                collection_name=self.collection_name,
                db_path=str(self.persist_path),
                db_exists=True,
                chunk_count=count,
                unique_sources=unique_sources,
            )
        except Exception as exc:
            logger.exception("Could not read ChromaDB stats: %s", exc)
            return VectorStoreStats(
                collection_name=self.collection_name,
                db_path=str(self.persist_path),
                db_exists=False,
                chunk_count=0,
                unique_sources=[],
            )
