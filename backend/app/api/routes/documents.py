"""
Document management routes:
  POST /api/documents/upload    — upload text or JSON file
  POST /api/documents/text      — upload raw text via JSON body
  GET  /api/documents           — list all documents
  GET  /api/documents/{doc_id}  — get document metadata
  GET  /api/documents/{doc_id}/chunks — inspect chunks (debug)
  DELETE /api/documents/{doc_id} — delete a document
"""
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.core.storage import store
from app.models.schemas import ChunkInfo, DocumentInfo, DocumentUploadResponse
from app.services.ingestion import ingestion_service
from app.services.retrieval import retrieval_engine

router = APIRouter()

ALLOWED_CONTENT_TYPES = {
    "text/plain",
    "application/json",
    "text/json",
    "application/octet-stream",
}


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(...)):
    raw_bytes = await file.read()
    try:
        raw_content = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File must be UTF-8 encoded text or JSON.",
        )

    filename = file.filename or "unnamed"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

    try:
        if ext == "json" or (
            file.content_type and "json" in file.content_type
        ):
            doc_id, chunk_count = ingestion_service.ingest_json(filename, raw_content)
        else:
            doc_id, chunk_count = ingestion_service.ingest_text(filename, raw_content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    retrieval_engine.invalidate_index()

    return DocumentUploadResponse(
        doc_id=doc_id,
        filename=filename,
        chunk_count=chunk_count,
        message=f"Document ingested and split into {chunk_count} chunks.",
    )



class TextUploadBody(BaseModel):
    content: str
    filename: Optional[str] = "inline_text.txt"
    content_type: Optional[str] = "text"


@router.post("/text", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_text(body: TextUploadBody):
    if not body.content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Content must not be empty.",
        )

    try:
        if body.content_type == "json":
            doc_id, chunk_count = ingestion_service.ingest_json(body.filename, body.content)
        else:
            doc_id, chunk_count = ingestion_service.ingest_text(body.filename, body.content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    retrieval_engine.invalidate_index()

    return DocumentUploadResponse(
        doc_id=doc_id,
        filename=body.filename,
        chunk_count=chunk_count,
        message=f"Document ingested and split into {chunk_count} chunks.",
    )



@router.get("/", response_model=list[DocumentInfo])
def list_documents():
    return store.list_documents()



@router.get("/{doc_id}", response_model=DocumentInfo)
def get_document(doc_id: str):
    doc = store.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return {k: v for k, v in doc.items() if k != "raw_content"}


@router.get("/{doc_id}/chunks", response_model=list[ChunkInfo])
def get_chunks(doc_id: str):
    if not store.get_document(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    chunks = store.get_chunks_for_doc(doc_id)
    return chunks

@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: str):
    deleted = store.delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    retrieval_engine.invalidate_index()