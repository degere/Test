import logging
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.db_models import AuditLog, Document, DocumentChunk
from app.services.ingestion import chunk_segments, extract_text_segments, validate_file
from app.services.llm import embed_texts

router = APIRouter(prefix="/documents", tags=["Documentos"])
settings = get_settings()


class DocumentOut(BaseModel):
    id: UUID
    filename: str
    mime_type: str
    file_size_bytes: int
    status: str


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> DocumentOut:
    """Sube, valida, extrae texto, genera embeddings e indexa un documento aislado por usuario."""
    file_bytes = await file.read()
    try:
        clean_name = validate_file(
            filename=file.filename or "documento.txt",
            content_type=file.content_type,
            size_bytes=len(file_bytes),
            max_mb=settings.MAX_UPLOAD_SIZE_MB,
        )
        segments = extract_text_segments(file_bytes, clean_name)
        chunks = chunk_segments(segments)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    doc = Document(
        user_id=user_id,
        filename=clean_name,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(file_bytes),
        status="processing",
    )
    db.add(doc)
    await db.flush()

    try:
        texts = [c["content"] for c in chunks]
        embeddings = embed_texts(texts)

        for chunk, emb in zip(chunks, embeddings):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    user_id=user_id,
                    content=chunk["content"],
                    metadata_=chunk["metadata"],
                    embedding=emb,
                )
            )
        doc.status = "ready"
        ip = request.client.host if request.client else None
        db.add(AuditLog(user_id=user_id, action="upload_doc", resource_id=doc.id, ip_address=ip, status="success"))
        await db.commit()
    except Exception as exc:
        logging.exception("Error al procesar documento: %s", exc)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al procesar el documento.",
        )

    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size_bytes,
        status=doc.status,
    )


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentOut]:
    """Lista los documentos pertenecientes únicamente al usuario autenticado."""
    rows = (
        await db.scalars(
            select(Document).where(Document.user_id == user_id).order_by(Document.created_at.desc())
        )
    ).all()
    return [
        DocumentOut(
            id=d.id,
            filename=d.filename,
            mime_type=d.mime_type,
            file_size_bytes=d.file_size_bytes,
            status=d.status,
        )
        for d in rows
    ]


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: UUID,
    request: Request,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Elimina un documento y sus chunks/embeddings asociados (Derecho de supresión - Ley 21.719)."""
    doc = await db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Documento no encontrado.")

    await db.delete(doc)
    ip = request.client.host if request.client else None
    db.add(AuditLog(user_id=user_id, action="delete_doc", resource_id=doc_id, ip_address=ip, status="success"))
    await db.commit()
