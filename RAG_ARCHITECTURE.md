# RAG Architecture — Phase 3

## 1. Pipeline Overview

```mermaid
flowchart LR
    Docs["Career Knowledge Base (.txt files)"] --> Loader["document_loader.py"]
    Loader --> Splitter["text_splitter.py (600 chars, 100 overlap)"]
    Splitter --> Embed["embeddings.py (all-MiniLM-L6-v2)"]
    Embed --> Chroma["vector_store.py (Persistent ChromaDB)"]

    UserQ["User Question / Resume Skills"] --> QEmbed["Query Embedding"]
    QEmbed --> Search["Cosine Similarity Retrieval (top_k)"]
    Chroma --> Search
    Search --> Ground["rag_service.py (Grounded Context Formatter)"]
    Ground --> Response["Answer + Sources + Similarity Scores"]
```

> **Note:** Phase 3 performs **grounded extractive retrieval** with zero external LLM calls. In **Phase 4**, Google Gemini (`google-genai`) will be connected after the retrieval step to synthesize conversational answers while keeping citations and grounding intact.

---

## 2. Knowledge Base Documents

Located in `backend/app/data/job_descriptions/`:

- `data_analyst.txt`
- `data_scientist.txt`
- `ml_engineer.txt`
- `python_developer.txt`
- `ai_engineer.txt`
- `business_analyst.txt`
- `generative_ai_developer.txt`
- `backend_developer.txt`
- `skills_roadmap.txt`

Each file includes structured metadata (`Role Title`, `Role ID`), job description, required/preferred skills, responsibilities, tools, education background, beginner-to-advanced learning roadmap, career progression, and interview preparation topics.

---

## 3. Design Decisions

- **Stable Chunk IDs (`<source>::chunk::<index>`)**: Re-indexing uses ChromaDB `upsert`, preventing duplicate records. Stale chunk IDs are automatically cleaned up.
- **Lazy Model Loading**: `SentenceTransformerEmbedder` loads weights only when indexing or querying, keeping FastAPI startup and unit tests fast.
- **Cosine Similarity Space (`hnsw:space: cosine`)**: Embeddings are L2-normalized so similarity scores cleanly map to `[0.0, 1.0]`.
- **Privacy Isolation**: Uploaded resumes are processed **in memory** and are **never** inserted into the shared ChromaDB knowledge base.
- **Honest Abstention**: When retrieved similarity falls below `RAG_MIN_SIMILARITY` (default `0.20`), the system returns `mode: "rag_insufficient_context"` instead of inventing facts.
- **Safe Fallback**: If ChromaDB is not yet indexed, `/api/career/ask` falls back cleanly to Phase 2 catalog mode (`mode: "catalog_fallback"`), and `/api/resume/analyze` continues returning Phase 2 results without failing.

---

## 4. API Reference (Phase 3 Additions & Updates)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/career/knowledge-base/status` | Reports `.txt` doc count, ChromaDB persistence, chunk count, model name, and `rag_ready` |
| `POST` | `/api/career/knowledge-base/index` | Triggers idempotent indexing (`{"reset": false}` or `true`) |
| `POST` | `/api/career/search` | Semantic vector search returning matching chunks + cosine similarity |
| `POST` | `/api/career/ask` | Grounded RAG Career Q&A with retrieved source references & excerpts |
| `POST` | `/api/resume/analyze` | Phase 2 analysis + optional `rag_matches` and `rag_sources` when indexed |

---

## 5. Known Limitations (Phase 3)

- Answers in `rag_chromadb` mode are **extractive** (selecting the most relevant lines from retrieved chunks plus deterministic skill-gap math). Natural conversational synthesis arrives in **Phase 4 (Google Gemini API)**.
- `ROLE_CATALOG` in Phase 2 still tracks the original 7 roles for deterministic `skill_coverage_percent` scoring so existing Phase 2 endpoints and tests remain 100% compatible; `Business Analyst` is searchable and retrievable via ChromaDB RAG.
- Local ChromaDB persistence (`backend/chroma_db/`) is suited for local development; production hosting (Phase 9) will require a persistent disk or managed vector database (e.g., Qdrant Cloud).
