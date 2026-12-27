"""Load structured career knowledge base documents from disk."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LoadedDocument:
    """Represents a single plain-text knowledge base document."""

    source: str          # Filename, e.g., "data_scientist.txt"
    title: str           # Human-readable title
    role_id: str         # Normalized identifier, e.g., "data_scientist" or "guide"
    content: str         # Full cleaned text content
    char_count: int


def _extract_metadata(filename: str, content: str) -> tuple[str, str]:
    """Extract Title / Role Title and Role ID headers from a knowledge base document."""
    stem = Path(filename).stem
    title = stem.replace("_", " ").title()
    role_id = stem.lower()

    for line in content.splitlines()[:10]:
        stripped = line.strip()
        if stripped.lower().startswith("role title:"):
            title = stripped.split(":", 1)[1].strip() or title
        elif stripped.lower().startswith("title:"):
            title = stripped.split(":", 1)[1].strip() or title
        elif stripped.lower().startswith("role id:"):
            role_id = stripped.split(":", 1)[1].strip().lower() or role_id

    return title, role_id


def load_knowledge_documents(knowledge_dir: Path) -> list[LoadedDocument]:
    """Read all non-empty .txt files in knowledge_dir in deterministic sorted order.

    Returns an empty list if the directory does not exist or contains no readable files.
    """
    if not knowledge_dir.exists() or not knowledge_dir.is_dir():
        logger.warning("Knowledge base directory not found: %s", knowledge_dir)
        return []

    documents: list[LoadedDocument] = []
    for file_path in sorted(knowledge_dir.glob("*.txt")):
        if not file_path.is_file():
            continue
        try:
            raw_text = file_path.read_text(encoding="utf-8")
        except Exception as exc:
            logger.warning("Skipping unreadable knowledge file %s: %s", file_path.name, exc)
            continue

        cleaned = raw_text.replace("\r\n", "\n").replace("\r", "\n").strip()
        if not cleaned:
            logger.warning("Skipping empty knowledge file: %s", file_path.name)
            continue

        title, role_id = _extract_metadata(file_path.name, cleaned)
        documents.append(
            LoadedDocument(
                source=file_path.name,
                title=title,
                role_id=role_id,
                content=cleaned,
                char_count=len(cleaned),
            )
        )

    logger.info("Loaded %d knowledge base documents from %s", len(documents), knowledge_dir)
    return documents
