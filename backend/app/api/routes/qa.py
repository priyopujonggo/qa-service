"""
QA routes:
  POST /api/qa/ask   — ask a question against all ingested documents
  GET  /api/qa/health — system health + stats
"""
from fastapi import APIRouter, HTTPException, status

from app.core.storage import store
from app.models.schemas import HealthResponse, QuestionRequest, QuestionResponse
from app.services.answer_generator import answer_generator
from app.services.retrieval import retrieval_engine
from app.core.config import settings

router = APIRouter()


@router.post("/ask", response_model=QuestionResponse)
def ask_question(body: QuestionRequest):
    if not store.list_documents():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No documents have been uploaded yet. Please upload content first.",
        )

    chunks, method = retrieval_engine.retrieve(
        question=body.question,
        top_k=body.top_k,
    )
    cached = "cache" in method

    response = answer_generator.generate(
        question=body.question,
        chunks=chunks,
        retrieval_method=method,
        cached=cached,
    )
    return response


@router.get("/health", response_model=HealthResponse)
def health():
    docs = store.list_documents()
    total_chunks = sum(d.get("chunk_count", 0) for d in docs)
    return HealthResponse(
        status="ok",
        document_count=len(docs),
        total_chunks=total_chunks,
        version=settings.VERSION,
    )