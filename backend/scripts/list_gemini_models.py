"""Helper script to list Gemini models available to your configured GEMINI_API_KEY.

Never prints your API key.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe scripts/list_gemini_models.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import settings  # noqa: E402


def main() -> int:
    if not settings.gemini_configured:
        print("ERROR: GEMINI_API_KEY is missing or still set to the placeholder in backend/.env.")
        return 1

    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    print("Available Gemini models supporting generateContent:\n")
    found = 0
    for model in client.models.list():
        actions = getattr(model, "supported_actions", None) or []
        name = getattr(model, "name", "")
        if "gemini" in name.lower() and (not actions or "generateContent" in actions):
            print(f"  - {name.removeprefix('models/')}")
            found += 1

    if found == 0:
        print("  (No matching Gemini models returned.)")
    print("\nCopy one model name above into GEMINI_MODEL in backend/.env and restart FastAPI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
