"""Secure document handling: validation, storage, and text extraction.

Only PDF, DOCX and plain-text documents are supported. Files are stored on
disk under the configured upload directory with a randomized stored name so
the original filename can never be used for path traversal.
"""
import hashlib
import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional, Tuple

from app.core.config import settings

logger = logging.getLogger("css.document")

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def validate_upload(file) -> Tuple[str, str, int]:
    """Validate an uploaded file and return (extension, mime_type, size).

    Raises ValueError with a user-facing message when the file is not allowed.
    """
    filename = getattr(file, "filename", "") or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext or 'none'}'. "
            f"Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )
    contents = file.file.read()
    size = len(contents)
    # Reset stream position for downstream readers.
    try:
        file.file.seek(0)
    except Exception:
        pass
    max_bytes = int(settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024
    if size == 0:
        raise ValueError("Uploaded file is empty")
    if size > max_bytes:
        raise ValueError(
            f"File too large: {size} bytes. Maximum allowed is {settings.MAX_UPLOAD_SIZE_MB} MB."
        )
    mime_type = ALLOWED_MIME_TYPES[ext]
    return ext, mime_type, size


def stored_path(upload_dir: str, ext: str) -> Tuple[str, str]:
    """Return a randomized stored filename and its absolute path."""
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    return stored_name, os.path.join(upload_dir, stored_name)


def save_file(file, upload_dir: str, ext: str) -> Tuple[str, str, int, str]:
    """Persist an uploaded file securely. Returns (stored_name, path, size, sha256)."""
    _, _, size = validate_upload(file)
    stored_name, path = stored_path(upload_dir, ext)
    sha256 = hashlib.sha256()
    with open(path, "wb") as out:
        shutil.copyfileobj(file.file, out, length=1024 * 1024)
        # Recompute hash from what was written by re-reading.
    file.file.seek(0)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha256.update(block)
    return stored_name, path, size, sha256.hexdigest()


def delete_file(path: Optional[str]) -> None:
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError as exc:
            logger.warning("Failed to delete stored file %s: %s", path, exc)


def extract_text(path: str, ext: str) -> str:
    """Extract plain text from a stored document."""
    if ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(path)
        parts = []
        for page in reader.pages:
            try:
                parts.append(page.extract_text() or "")
            except Exception as exc:  # pragma: no cover - best effort
                logger.warning("Failed to extract a PDF page: %s", exc)
        return "\n".join(parts)
    if ext == ".docx":
        from docx import Document

        doc = Document(path)
        parts = []
        for para in doc.paragraphs:
            if para.text:
                parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text for cell in row.cells]
                parts.append(" | ".join(cells))
        return "\n".join(parts)
    raise ValueError(f"Unsupported file type for extraction: {ext}")
