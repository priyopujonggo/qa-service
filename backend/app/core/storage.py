"""
Thread-safe in-memory storage with optional JSON persistence.
Documents and their processed chunks are stored here.
"""
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from app.core.config import settings


class DocumentStore:
    """Central store for documents and their chunks."""

    def __init__(self):
        self._lock = threading.RLock()
        self._documents: Dict[str, dict] = {}
        self._chunks: Dict[str, List[dict]] = {} 
        self._persist_path = settings.DATA_DIR / "store.json"
        self._load()

    def add_document(
        self,
        filename: str,
        raw_content: str,
        content_type: str = "text",
    ) -> str:
        doc_id = str(uuid.uuid4())
        doc = {
            "id": doc_id,
            "filename": filename,
            "content_type": content_type,
            "raw_content": raw_content,
            "created_at": datetime.utcnow().isoformat(),
            "chunk_count": 0,
        }
        with self._lock:
            self._documents[doc_id] = doc
            self._chunks[doc_id] = []
        return doc_id

    def set_chunks(self, doc_id: str, chunks: List[dict]) -> None:
        with self._lock:
            self._chunks[doc_id] = chunks
            self._documents[doc_id]["chunk_count"] = len(chunks)
        self._persist()

    def get_document(self, doc_id: str) -> Optional[dict]:
        return self._documents.get(doc_id)

    def list_documents(self) -> List[dict]:
        with self._lock:
            return [
                {k: v for k, v in d.items() if k != "raw_content"}
                for d in self._documents.values()
            ]

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
            if doc_id not in self._documents:
                return False
            del self._documents[doc_id]
            self._chunks.pop(doc_id, None)
        self._persist()
        return True

    def get_all_chunks(self) -> List[dict]:
        """Return all chunks from all documents (for index building)."""
        with self._lock:
            result = []
            for doc_id, chunks in self._chunks.items():
                for chunk in chunks:
                    result.append({**chunk, "doc_id": doc_id})
            return result

    def get_chunks_for_doc(self, doc_id: str) -> List[dict]:
        return self._chunks.get(doc_id, [])

    def _persist(self):
        try:
            payload = {
                "documents": self._documents,
                "chunks": self._chunks,
            }
            self._persist_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2)
            )
        except Exception:
            pass

    def _load(self):
        if not self._persist_path.exists():
            return
        try:
            payload = json.loads(self._persist_path.read_text())
            self._documents = payload.get("documents", {})
            self._chunks = payload.get("chunks", {})
        except Exception:
            pass


store = DocumentStore()