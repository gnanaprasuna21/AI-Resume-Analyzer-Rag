# Phase 4: Google Gemini API Integration Guide

This project uses the official modern **`google-genai`** Python SDK with structured Pydantic outputs (`response_schema`), grounded in **ChromaDB RAG** context, with safe local fallbacks if Gemini is unconfigured or unavailable.

---

## 1. Set Your `GEMINI_MODEL` in `backend/.env`

I verified that `GEMINI_API_KEY` is present in `backend/.env`, **but `GEMINI_MODEL` is still set to the placeholder `your_supported_gemini_model`.**

Run this helper script to list the exact Gemini models enabled for your API key (it never prints your API key):

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe scripts/list_gemini_models.py
```

Then open `backend/.env` and replace `your_supported_gemini_model` with one of the listed model names, for example:

```env
GEMINI_MODEL=<paste_a_model_name_from_list_gemini_models>
```

---

## 2. Ensure ChromaDB Knowledge Base Is Indexed

If you haven't run Phase 3 indexing yet:

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe scripts/index_knowledge_base.py
```

---

## 3. Start Backend & Frontend

**Terminal 1 (Backend)**
```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 (Frontend)**
```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\frontend"
npm.cmd run dev
```

---

## 4. Verify Phase 4 Endpoints

1. **`GET /api/career/gemini/status`** → confirms `gemini_ready: true` and shows the configured model name (never exposes `GEMINI_API_KEY`).
2. **`POST /api/resume/analyze`** → returns extracted facts, rule-based skill coverage, RAG matches, **AI Resume Insights (`ai_insights`)**, and a **Personalized Learning Roadmap (`ai_learning_roadmap`)**.
3. **`POST /api/career/ask`** → returns **`mode: "rag_gemini"`** with retrieved source references and expandable chunk excerpts.
4. **`POST /api/career/roadmap`** → generates a beginner-to-advanced learning roadmap for any target role.

---

## 5. Run Automated Tests (No API Key Required)

All Gemini calls are mocked in `backend/tests/test_gemini.py`:

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 6. Privacy Note

When Gemini is enabled, structured resume facts (`skills`, `education`, `experience`, `internships`, `projects`, `certifications` — **excluding** email and phone number) are sent to the Google Gemini API. Private resumes are **never** stored permanently or added to ChromaDB.
