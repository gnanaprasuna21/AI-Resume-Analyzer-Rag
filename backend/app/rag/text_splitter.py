"""Overlapping text chunking utility that preserves document metadata and unique IDs."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.rag.document_loader import LoadedDocument


@dataclass(frozen=True)
class DocumentChunk:
    """A single chunk ready to be embedded and stored in ChromaDB."""

    chunk_id: str
    text: str
    source: str
    title: str
    role_id: str
    chunk_index: int
    total_chunks: int
    content_hash: str

    def to_metadata(self) -> dict[str, str | int]:
        """Return ChromaDB-compatible metadata dictionary."""
        return {
            "source": self.source,
            "title": self.title,
            "role_id": self.role_id,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
            "content_hash": self.content_hash,
        }


def split_text(
    text: str,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph/sentence/word boundaries."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    text_length = len(cleaned)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        # If we're not at the end of the text, try to break cleanly at a natural boundary.
        if end < text_length:
            search_start = start + max(chunk_size // 2, 1)
            window = cleaned[search_start:end]
            split_offset = -1
            for separator in ("\n\n", "\n", ". ", " "):
                idx = window.rfind(separator)
                if idx != -1:
                    split_offset = idx + len(separator)
                    break
            if split_offset != -1:
                end = search_start + split_offset

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = max(end - chunk_overlap, start + 1)
        start = next_start

    return chunks


def _build_chunk_id(source: str, chunk_index: int) -> str:
    """Create a stable, unique ID per source file and chunk index to prevent duplicates."""
    safe_source = source.lower().replace(" ", "_")
    return f"{safe_source}::chunk::{chunk_index}"


def chunk_documents(
    documents: list[LoadedDocument],
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    """Split a list of LoadedDocuments into DocumentChunks with preserved metadata."""
    all_chunks: list[DocumentChunk] = []

    for doc in documents:
        pieces = split_text(doc.content, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        total = len(pieces)
        for idx, piece in enumerate(pieces):
            digest = hashlib.sha256(piece.encode("utf-8")).hexdigest()[:16]
            all_chunks.append(
                DocumentChunk(
                    chunk_id=_build_chunk_id(doc.source, idx),
                    text=piece,
                    source=doc.source,
                    title=doc.title,
                    role_id=doc.role_id,
                    chunk_index=idx,
                    total_chunks=total,
                    content_hash=digest,
                )
            )

    return all_chunks
