from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    doc_id: str
    filename: str
    chunk_count: int
    message: str


class DocumentInfo(BaseModel):
    id: str
    filename: str
    content_type: str
    created_at: str
    chunk_count: int


class ChunkInfo(BaseModel):
    chunk_id: str
    doc_id: str
    index: int
    text: str
    word_count: int


class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    top_k: Optional[int] = Field(default=None, ge=1, le=20)


class SourceReference(BaseModel):
    doc_id: str
    filename: str
    chunk_index: int
    chunk_text: str
    score: float


class QuestionResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceReference]
    retrieval_method: str
    cached: bool = False

class HealthResponse(BaseModel):
    status: str
    document_count: int
    total_chunks: int
    version: str