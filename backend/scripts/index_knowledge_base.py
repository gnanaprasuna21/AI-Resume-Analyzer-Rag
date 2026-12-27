"""Standalone CLI script to index the career knowledge base into ChromaDB.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe scripts/index_knowledge_base.py
    .\\.venv\\Scripts\\python.exe scripts/index_knowledge_base.py --reset
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Allow running directly as `python scripts/index_knowledge_base.py`
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.rag_service import get_rag_service  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Index career knowledge base .txt documents into persistent ChromaDB."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete and recreate the ChromaDB collection before indexing.",
    )
    args = parser.parse_args()

    rag = get_rag_service()
    result = rag.index_knowledge_base(reset=args.reset)

    print("\n=== Knowledge Base Indexing Summary ===")
    print(f"Status:              {result.status}")
    print(f"Collection:          {result.collection_name}")
    print(f"Embedding model:     {result.embedding_model}")
    print(f"Documents processed: {result.documents_processed}")
    print(f"Chunks indexed:      {result.chunks_indexed}")
    print(f"Documents:           {', '.join(result.indexed_documents) if result.indexed_documents else 'None'}")
    print(f"Message:             {result.message}")
    print("=======================================\n")

    return 0 if result.status == "indexed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
