import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ingestion import chunk_segments, sanitize_filename, validate_file

client = TestClient(app)


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_sanitize_filename_prevents_path_traversal():
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("mi archivo (1).pdf") == "mi_archivo__1_.pdf"


def test_validate_file_valid_and_invalid():
    assert validate_file("doc.pdf", "application/pdf", 1024, 10) == "doc.pdf"
    assert validate_file("nota.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", 500, 10) == "nota.docx"

    with pytest.raises(ValueError, match="Formato no permitido"):
        validate_file("script.exe", "application/octet-stream", 100, 10)

    with pytest.raises(ValueError, match="debe pesar entre"):
        validate_file("grande.pdf", "application/pdf", 11 * 1024 * 1024, 10)


def test_chunk_segments_preserves_metadata():
    segments = [{"text": "A" * 1500, "metadata": {"filename": "test.pdf", "page": 2}}]
    chunks = chunk_segments(segments, chunk_size=1000, overlap=200)
    assert len(chunks) == 2
    assert chunks[0]["metadata"]["page"] == 2
    assert chunks[0]["metadata"]["chunk_index"] == 0
    assert chunks[1]["metadata"]["chunk_index"] == 1
