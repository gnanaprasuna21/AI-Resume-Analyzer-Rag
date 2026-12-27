# Phase 3: RAG Setup Guide (Windows PowerShell)

This guide explains how to initialize the persistent **ChromaDB** knowledge base using **Sentence Transformers (`all-MiniLM-L6-v2`)** and run the upgraded Phase 3 backend and frontend.

---

## 1. Activate Your Existing Virtual Environment (Optional)

You can keep using your existing `backend\.venv` — do **not** delete or recreate it.

If PowerShell blocks `Activate.ps1`, simply call `.\.venv\Scripts\python.exe` directly (all commands below do this so they always work).

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
```

---

## 2. Verify / Install Dependencies

All Phase 3 dependencies (`chromadb`, `sentence-transformers`, `PyMuPDF`, `fastapi`, `pytest`, etc.) are already listed in `backend/requirements.txt`. If needed, run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 3. Initialize the Persistent Knowledge Base (ChromaDB)

Run the standalone indexing script from `backend/`:

```powershell
.\.venv\Scripts\python.exe scripts/index_knowledge_base.py
```

To delete and rebuild the collection cleanly:

```powershell
.\.venv\Scripts\python.exe scripts/index_knowledge_base.py --reset
```

> **First run note:** `sentence-transformers` downloads the `all-MiniLM-L6-v2` model (~90 MB) once and caches it locally. Subsequent runs are much faster and work offline.
>
> Running the script again is safe — deterministic IDs (`<filename>::chunk::<index>`) prevent duplicate records, and stale chunks are removed automatically.

The persistent vector database is saved locally in `backend/chroma_db/` (already ignored by `.gitignore`).

---

## 4. Start Backend (Terminal 1)

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- Health check: `http://localhost:8000/api/health`
- Swagger UI: `http://localhost:8000/docs`

---

## 5. Start Frontend (Terminal 2)

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\frontend"
npm.cmd run dev
```

Open `http://localhost:5173`.

---

## 6. Test the New Phase 3 Endpoints

In Swagger UI (`http://localhost:8000/docs`):

1. **`GET /api/career/knowledge-base/status`**
   - Confirms `rag_ready: true`, document count (`9`), and `indexed_chunk_count > 0`.
2. **`POST /api/career/knowledge-base/index`**
   - Body: `{"reset": false}` (safe idempotent re-index).
3. **`POST /api/career/search`**
   - Body: `{"query": "Which skills do I need for Business Analyst and dashboards?", "top_k": 4}`
4. **`POST /api/career/ask`**
   - Body: `{"question": "What skills am I missing for a Data Scientist role?", "skills": ["Python", "SQL", "Pandas"], "target_role": "Data Scientist"}`
   - Verify `mode` is `"rag_chromadb"`, `retrieval_used` is `true`, and `sources` lists the matching `.txt` files.
5. **`POST /api/resume/analyze`**
   - Upload a PDF or DOCX resume → existing Phase 2 fields remain unchanged, plus `rag_matches`, `rag_sources`, and `rag_retrieval_used: true` when indexed.

---

## 7. Run Automated Tests

```powershell
cd "C:\Users\Gnana Prasuna\.gemini\antigravity\scratch\AI-Resume-Analyzer-RAG\backend"
.\.venv\Scripts\python.exe -m pytest -v
```

*(Automated tests use a deterministic mock embedder so they run quickly offline without downloading model weights.)*

---

## 8. Troubleshooting

- **First-time indexing fails with connection error:** Check your internet connection so Hugging Face can download `all-MiniLM-L6-v2` into the local cache.
- **`rag_status: "documents_ready_not_indexed"`:** Run `scripts/index_knowledge_base.py` or click **Index Knowledge Base** inside the React UI banner.
- **Career Q&A says `Catalog Fallback`:** That means ChromaDB has not been indexed yet. Existing Phase 2 functionality keeps working safely until you index it.
