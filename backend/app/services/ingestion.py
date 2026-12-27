import io
import re
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/markdown",
    "text/plain",
    "application/octet-stream",  # Algunos clientes envían .md como octet-stream
}


def sanitize_filename(filename: str) -> str:
    """Elimina rutas y caracteres peligrosos para prevenir path traversal."""
    name = Path(filename).name
    return re.sub(r"[^a-zA-Z0-9._-]", "_", name)


def validate_file(filename: str, content_type: str | None, size_bytes: int, max_mb: int) -> str:
    """Valida extensión, MIME y tamaño máximo. Retorna el nombre sanitizado."""
    clean_name = sanitize_filename(filename)
    ext = Path(clean_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Formato no permitido ({ext}). Usa: PDF, DOCX, MD o TXT.")
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Tipo MIME no permitido: {content_type}")
    max_bytes = max_mb * 1024 * 1024
    if size_bytes == 0 or size_bytes > max_bytes:
        raise ValueError(f"El archivo debe pesar entre 1 byte y {max_mb} MB.")
    return clean_name


def extract_text_segments(file_bytes: bytes, filename: str) -> list[dict[str, Any]]:
    """Extrae texto por página o sección manteniendo metadatos."""
    ext = Path(filename).suffix.lower()
    segments: list[dict[str, Any]] = []

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                segments.append({"text": text, "metadata": {"filename": filename, "page": idx}})
    elif ext == ".docx":
        doc = DocxDocument(io.BytesIO(file_bytes))
        full_text = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
        if full_text:
            segments.append({"text": full_text, "metadata": {"filename": filename, "page": 1}})
    else:
        text = file_bytes.decode("utf-8", errors="replace").strip()
        if text:
            segments.append({"text": text, "metadata": {"filename": filename, "page": 1}})

    if not segments:
        raise ValueError("No se pudo extraer texto legible del documento.")
    return segments


def chunk_segments(
    segments: list[dict[str, Any]],
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[dict[str, Any]]:
    """Divide los segmentos en chunks con solapamiento preservando metadatos."""
    chunks: list[dict[str, Any]] = []
    chunk_index = 0

    for seg in segments:
        text = seg["text"]
        base_meta = seg["metadata"]
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    {
                        "content": chunk_text,
                        "metadata": {**base_meta, "chunk_index": chunk_index},
                    }
                )
                chunk_index += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)

    return chunks
