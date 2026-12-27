import time
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.db_models import AuditLog
from app.services.llm import generate_rag_answer
from app.services.retrieval import hybrid_search_and_rerank

router = APIRouter(prefix="/chat", tags=["Chat RAG"])


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class Citation(BaseModel):
    filename: str
    page: int | str
    score: float


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    latency_ms: int


@router.post("/query", response_model=QueryResponse)
async def query_rag(
    payload: QueryRequest,
    request: Request,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> QueryResponse:
    """Responde preguntas usando búsqueda híbrida + reranking + Gemini con citas."""
    start = time.perf_counter()

    chunks = await hybrid_search_and_rerank(db=db, user_id=user_id, query=payload.question)
    answer = generate_rag_answer(question=payload.question, chunks=chunks)

    latency_ms = int((time.perf_counter() - start) * 1000)

    ip = request.client.host if request.client else None
    db.add(AuditLog(user_id=user_id, action="query_rag", ip_address=ip, status="success"))
    await db.commit()

    citations = [
        Citation(
            filename=c["metadata"].get("filename", "documento"),
            page=c["metadata"].get("page", "?"),
            score=round(float(c.get("score", 0.0)), 4),
        )
        for c in chunks
    ]

    return QueryResponse(answer=answer, citations=citations, latency_ms=latency_ms)
