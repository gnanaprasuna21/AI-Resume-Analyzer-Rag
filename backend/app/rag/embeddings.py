"""Sentence-Transformers embedding service using lazy model loading."""

from __future__ import annotations

import logging
from typing import Protocol

logger = logging.getLogger(__name__)


class EmbeddingProvider(Protocol):
    """Protocol allowing real SentenceTransformer or mock providers in tests."""

    model_name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...

    def embed_query(self, query: str) -> list[float]:
        ...


class SentenceTransformerEmbedder:
    """Lazy wrapper around sentence-transformers (default: all-MiniLM-L6-v2)."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None

    def _load_model(self):
        if self._model is None:
            logger.info("Loading embedding model: %s", self.model_name)
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
            except Exception as exc:
                logger.exception("Failed to load embedding model %s", self.model_name)
                raise RuntimeError(
                    f"Could not load embedding model '{self.model_name}'. "
                    "Ensure sentence-transformers is installed and the model can be downloaded or cached locally."
                ) from exc
        return self._model

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate normalized dense vector embeddings for a batch of texts."""
        if not texts:
            return []
        model = self._load_model()
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> list[float]:
        """Generate a normalized embedding vector for a single query string."""
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Query text cannot be empty.")
        return self.embed_texts([cleaned])[0]
