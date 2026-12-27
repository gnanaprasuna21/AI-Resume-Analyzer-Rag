"""Application configuration loaded safely from environment variables."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

# Load backend/.env if present (never raises if missing).
load_dotenv(dotenv_path=ENV_PATH)


def _parse_origins(raw_value: str) -> list[str]:
    """Parse one or more comma-separated frontend origins for CORS."""
    origins = [item.strip().rstrip("/") for item in raw_value.split(",") if item.strip()]
    if not origins:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Ensure localhost and 127.0.0.1 equivalents are convenient in local dev
    if "http://localhost:5173" in origins and "http://127.0.0.1:5173" not in origins:
        origins.append("http://127.0.0.1:5173")
    return origins


class Settings:
    """Centralized runtime settings."""

    APP_NAME: str = "AI Resume Analyzer & Career Recommendation API"
    APP_VERSION: str = "0.4.0"
    PHASE: str = "4-gemini-integration"

    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    ALLOWED_ORIGINS: list[str] = _parse_origins(FRONTEND_URL)

    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))
    MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # Phase 3 RAG configuration
    CHROMA_DB_PATH: Path = (BASE_DIR / os.getenv("CHROMA_DB_PATH", "./chroma_db")).resolve()
    KNOWLEDGE_BASE_DIR: Path = Path(__file__).resolve().parent / "data" / "job_descriptions"
    CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "career_knowledge_base")
    EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "4"))
    RAG_CHUNK_SIZE: int = int(os.getenv("RAG_CHUNK_SIZE", "600"))
    RAG_CHUNK_OVERLAP: int = int(os.getenv("RAG_CHUNK_OVERLAP", "100"))
    RAG_MIN_SIMILARITY: float = float(os.getenv("RAG_MIN_SIMILARITY", "0.20"))

    # Phase 4 Google Gemini API configuration — never exposed via API.
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "").strip()
    GEMINI_MAX_OUTPUT_TOKENS: int = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "1200"))

    @property
    def gemini_configured(self) -> bool:
        """Return True only when a non-placeholder API key is configured."""
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY != "your_gemini_api_key")

    @property
    def gemini_model_configured(self) -> bool:
        """Return True only when a non-placeholder Gemini model name is configured."""
        return bool(self.GEMINI_MODEL and self.GEMINI_MODEL != "your_supported_gemini_model")

    @property
    def gemini_ready(self) -> bool:
        """Return True when both GEMINI_API_KEY and GEMINI_MODEL are set."""
        return self.gemini_configured and self.gemini_model_configured


settings = Settings()
