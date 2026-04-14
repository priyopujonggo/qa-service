"""
Ingestion service: parse uploaded content → process → store chunks.
Supports:
  - Plain text (.txt)
  - JSON (flat key-value or list of objects → concatenated text)
  - CSV-like JSON arrays
"""
import json
from typing import Tuple

from app.core.storage import store
from app.services.processing import processor


class IngestionService:

    def ingest_text(self, filename: str, raw_content: str) -> Tuple[str, int]:
        """
        Ingest plain text content.
        Returns (doc_id, chunk_count).
        """
        doc_id = store.add_document(
            filename=filename,
            raw_content=raw_content,
            content_type="text",
        )
        chunks = processor.process_document(raw_content, doc_id, filename)
        store.set_chunks(doc_id, chunks)
        return doc_id, len(chunks)

    def ingest_json(self, filename: str, raw_content: str) -> Tuple[str, int]:
        """
        Parse JSON and convert to a readable text representation,
        then run through the normal text pipeline.
        """
        try:
            data = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON: {exc}") from exc

        text = self._json_to_text(data)
        doc_id = store.add_document(
            filename=filename,
            raw_content=raw_content,
            content_type="json",
        )
        chunks = processor.process_document(text, doc_id, filename)
        store.set_chunks(doc_id, chunks)
        return doc_id, len(chunks)

    def _json_to_text(self, data) -> str:
        """Recursively flatten JSON into readable prose."""
        if isinstance(data, str):
            return data
        if isinstance(data, (int, float, bool)):
            return str(data)
        if isinstance(data, list):
            parts = []
            for i, item in enumerate(data):
                parts.append(f"Item {i + 1}: {self._json_to_text(item)}")
            return "\n".join(parts)
        if isinstance(data, dict):
            parts = []
            for key, value in data.items():
                readable_key = str(key).replace("_", " ").replace("-", " ").title()
                readable_val = self._json_to_text(value)
                parts.append(f"{readable_key}: {readable_val}")
            return "\n".join(parts)
        return str(data)


ingestion_service = IngestionService()