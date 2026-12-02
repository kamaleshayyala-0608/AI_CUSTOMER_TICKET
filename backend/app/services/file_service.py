import os
import uuid
import shutil
from typing import Optional
from fastapi import UploadFile

from app.core.config import settings


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".png", ".jpg", ".jpeg", ".png", ".zip"}
MAX_FILE_SIZE = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def validate_upload(file: UploadFile) -> None:
    if not file.filename:
        raise ValueError("No filename provided")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File type '{ext}' is not allowed")


def save_upload(file: UploadFile, ticket_id: str, upload_dir: Optional[str] = None) -> str:
    base_dir = upload_dir or settings.UPLOAD_DIR
    ticket_dir = os.path.join(base_dir, "tickets", ticket_id)
    os.makedirs(ticket_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4()}{os.path.splitext(file.filename)[1].lower()}"
    stored_path = os.path.join(ticket_dir, stored_name)
    with open(stored_path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return stored_path
