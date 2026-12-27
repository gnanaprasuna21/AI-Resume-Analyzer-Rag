# AI-Powered Resume Analyzer & Career Recommendation System

Full-stack web application built with **React + Vite**, **FastAPI**, **PyMuPDF**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, **ChromaDB**, and the **Google Gemini API (`google-genai`)**.

> **Current Stage:** Phase 2 – Backend Development (rule-based parsing, skill categorization, role recommendations, REST API, CORS, frontend connection, and automated tests). RAG (Phase 3) and Gemini AI (Phase 4) will layer onto this architecture next.

---

## Project Structure

```text
AI-Resume-Analyzer-RAG/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, global error handler, /api/health
│   │   ├── config.py                # Environment variable configuration
│   │   ├── data/
│   │   │   ├── roles_catalog.py     # Skill taxonomy & 7 target career roles
│   │   │   └── job_descriptions/    # Career .txt docs (added in Phase 3)
│   │   ├── models/
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── routes/
│   │   │   ├── resume_routes.py     # POST /api/resume/analyze
│   │   │   └── career_routes.py     # Roles, recommend, ask, knowledge-base status
│   │   ├── services/
│   │   │   ├── file_extractor.py    # In-memory PDF (PyMuPDF) & DOCX (stdlib XML) extraction
│   │   │   ├── resume_parser.py     # Rule-based fact extraction
│   │   │   ├── skill_analyzer.py    # Skill categorization & feedback
│   │   │   └── job_matcher.py       # Deterministic skill coverage & catalog Q&A
│   │   ├── rag/                     # ChromaDB + Sentence Transformers (Phase 3)
│   │   └── database/                # Reserved for optional persistence
│   ├── scripts/                     # Indexing scripts (Phase 3)
│   ├── tests/
│   │   ├── test_services.py         # Unit tests
│   │   └── test_api.py              # REST API integration tests
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── UploadForm.jsx
    │   │   ├── AnalysisResults.jsx
    │   │   └── CareerChatTest.jsx
    │   ├── services/
    │   │   └── api.js               # Axios API client
    │   ├── styles/
    │   │   └── index.css
    │   ├── App.jsx
    │   └── main.jsx
    ├── package.json
    └── .env.example
```

---

## Setup & Local Execution (Windows PowerShell)

### 1. Backend (Port 8000)

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # (Only needed if backend\.env doesn't exist yet)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

> **Note:** No extra package is needed for `.docx` extraction — it uses Python's built-in `zipfile` and `xml.etree.ElementTree` with XML/zip-bomb safety guards.

### 2. Frontend (Port 5173)

Open a second terminal:

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\frontend"
Copy-Item .env.example .env   # (Only needed if frontend\.env doesn't exist yet)
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173` in your browser.

---

## Running Backend Tests

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Phase 2 REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Check backend health, phase, and supported formats |
| `POST` | `/api/resume/analyze` | Upload PDF/DOCX (`multipart/form-data`, field: `file`) for parsing, skill analysis & role matching |
| `GET` | `/api/career/roles` | List all 7 career roles and their required/preferred skills |
| `POST` | `/api/career/recommend` | Score and rank roles for supplied skills, education & experience |
| `POST` | `/api/career/ask` | Rule-based career Q&A grounded in the role catalog (RAG + Gemini coming in Phases 3–4) |
| `GET` | `/api/career/knowledge-base/status` | Check RAG knowledge base & ChromaDB directory status |

Interactive API documentation (Swagger UI): `http://localhost:8000/docs`

---

## Privacy & Security

- Uploaded resumes are processed **strictly in memory** and are never saved permanently.
- Private resumes are never logged or added to the shared knowledge base.
- Skill coverage is calculated transparently as:
  `Skill Coverage (%) = (Matched Required Skills / Total Required Skills) × 100`
  It measures overlap with role requirements, **not** probability of getting hired.
- API keys stay in `backend/.env` and are never exposed to the frontend or Git.
