"""Main FastAPI application entrypoint."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.models.schemas import HealthResponse
from app.routes.career_routes import router as career_router
from app.routes.resume_routes import router as resume_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "REST API for PDF/DOCX resume parsing, skill categorization, rule-based "
        "career recommendations, and future RAG + Gemini AI integration."
    ),
    version=settings.APP_VERSION,
)

# Restrict CORS to configured frontend origin(s).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Prevent leaking stack traces or secret details on unexpected server errors."""
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again later."},
    )


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Health check endpoint confirming the API is running."""
    return HealthResponse(
        status="ok",
        phase=settings.PHASE,
        version=settings.APP_VERSION,
        gemini_configured=settings.gemini_configured,
        gemini_model_configured=settings.gemini_model_configured,
        gemini_ready=settings.gemini_ready,
        supported_upload_formats=["pdf", "docx"],
    )


app.include_router(resume_router)
app.include_router(career_router)
