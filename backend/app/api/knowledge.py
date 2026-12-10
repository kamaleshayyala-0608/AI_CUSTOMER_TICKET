import os
import uuid
import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.config import settings
from app.services.document_service import validate_upload, save_file, delete_file, extract_text
from app.services.rag_service import RAGService
from app.repositories.knowledge import KnowledgeDocumentRepository, KnowledgeChunkRepository
from app.repositories.ai import AuditLogRepository
from app.models import KnowledgeDocument, KnowledgeChunk, User, AuditLog
from app.schemas.knowledge import (
    KnowledgeDocumentCreate, KnowledgeDocumentOut, KnowledgeDocumentUpdate,
    KnowledgeChunkOut, KnowledgeSearchRequest, KnowledgeSearchResult,
)

logger = logging.getLogger("css.knowledge")

router = APIRouter()

# Processing lifecycle statuses.
PROCESSING_UPLOADED = "UPLOADED"
PROCESSING_PROCESSING = "PROCESSING"
PROCESSING_PROCESSED = "PROCESSED"
PROCESSING_FAILED = "FAILED"


def _document_to_out(doc: KnowledgeDocument) -> KnowledgeDocumentOut:
    return KnowledgeDocumentOut.model_validate(doc)


@router.get("/documents", response_model=List[KnowledgeDocumentOut],
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def list_documents(
    status: Optional[str] = None,
    category: Optional[str] = None,
    product_id: Optional[str] = None,
    product_name: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = KnowledgeDocumentRepository(db)
    # Customers only see approved, customer-visible documents.
    if current_user.role and current_user.role.name == "Customer":
        status = "APPROVED"
    docs = repo.get_all(
        skip=(page - 1) * page_size, limit=page_size, status=status,
        category=category, search=search, product_id=product_id,
        product_name=product_name,
    )
    return [_document_to_out(d) for d in docs]


@router.get("/documents/{doc_id}", response_model=KnowledgeDocumentOut,
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def get_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    role_name = current_user.role.name if current_user.role else None
    if role_name == "Customer" and (doc.status != "APPROVED" or doc.internal):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not available")
    return _document_to_out(doc)


@router.post("/documents/upload", response_model=KnowledgeDocumentOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator"]))])
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=300),
    product_name: Optional[str] = Form(None, max_length=200),
    product_id: Optional[str] = Form(None, max_length=100),
    category: Optional[str] = Form(None, max_length=100),
    description: Optional[str] = Form(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a product knowledge document (Administrator only).

    The file is stored securely, extracted, chunked, embedded and indexed in
    pgvector. Processing status moves UPLOADED -> PROCESSING -> PROCESSED/FAILED.
    Administrator uploads are approved for customer-facing retrieval immediately.
    """
    try:
        ext, mime_type, size = validate_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Duplicate handling: same title + product_id already exists.
    repo = KnowledgeDocumentRepository(db)
    if repo.exists_by_title_and_product(title, product_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A document with this title and product already exists.",
        )

    stored_name, path, size, sha256 = save_file(file, settings.UPLOAD_DIR, ext)
    original_filename = getattr(file, "filename", None) or "upload"

    doc = KnowledgeDocument(
        id=uuid.uuid4(),
        title=title,
        product_name=product_name,
        product_id=product_id,
        category=category,
        description=description,
        document_type=mime_type,
        status="APPROVED",
        version="1.0",
        file_path=path,
        original_filename=original_filename,
        mime_type=mime_type,
        file_size=size,
        processing_status=PROCESSING_UPLOADED,
        created_by_id=current_user.id,
        approved_by_id=current_user.id,
        approved_at=datetime.now(timezone.utc),
        internal=False,
    )
    created = repo.create(doc)

    # Mark processing.
    created.processing_status = PROCESSING_PROCESSING
    repo.update(created)

    # Extract -> chunk -> embed -> store.
    try:
        text = extract_text(path, ext)
        if not text or not text.strip():
            raise ValueError("No text could be extracted from the document")
        count = RAGService(db=db).ingest_document(created, text)
        created.processing_status = PROCESSING_PROCESSED
        logger.info("Document %s processed: %d chunks embedded", created.id, count)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Document processing failed for %s", created.id)
        created.processing_status = PROCESSING_FAILED
        created.processing_error = str(exc)[:1000]
    repo.update(created)
    db.refresh(created)
    return _document_to_out(created)


@router.get("/documents/{doc_id}/download",
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def download_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    role_name = current_user.role.name if current_user.role else None
    if role_name == "Customer" and (doc.status != "APPROVED" or doc.internal):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not available")
    if not doc.file_path or not os.path.exists(doc.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")

    def iter_file():
        with open(doc.file_path, "rb") as f:
            yield from f

    headers = {"Content-Disposition": f'attachment; filename="{doc.original_filename or doc.title}"'}
    return StreamingResponse(iter_file(), media_type=doc.mime_type or "application/octet-stream", headers=headers)


@router.patch("/documents/{doc_id}", response_model=KnowledgeDocumentOut,
              dependencies=[Depends(require_role(["Administrator"]))])
def update_document(doc_id: str, doc_in: KnowledgeDocumentUpdate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    data = doc_in.model_dump(exclude_unset=True)
    if data.get("status") == "APPROVED" and (current_user.role.name if current_user.role else None) != "Administrator":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Administrators may approve documents")
    if data.get("status") == "APPROVED":
        doc.approved_by_id = current_user.id
        doc.approved_at = datetime.now(timezone.utc)
    for field, value in data.items():
        setattr(doc, field, value)
    updated = repo.update(doc)
    if updated.status == "APPROVED" and updated.content:
        RAGService(db=db).ingest_document(updated, updated.content)
    return _document_to_out(updated)


@router.post("/documents/{doc_id}/replace", response_model=KnowledgeDocumentOut,
             dependencies=[Depends(require_role(["Administrator"]))])
def replace_document(doc_id: str, file: UploadFile = File(...), current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Replace the stored file of a document and re-process it."""
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    try:
        ext, mime_type, size = validate_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    # Remove old file.
    delete_file(doc.file_path)
    stored_name, path, size, _sha = save_file(file, settings.UPLOAD_DIR, ext)
    doc.file_path = path
    doc.original_filename = getattr(file, "filename", None) or doc.original_filename or "upload"
    doc.mime_type = mime_type
    doc.file_size = size
    doc.document_type = mime_type
    doc.processing_status = PROCESSING_UPLOADED
    doc.processing_error = None
    # Keep existing title/category/product metadata unless document is re-approved.
    updated = repo.update(doc)
    try:
        text = extract_text(path, ext)
        if not text or not text.strip():
            raise ValueError("No text could be extracted from the document")
        count = RAGService(db=db).ingest_document(updated, text)
        updated.processing_status = PROCESSING_PROCESSED
        logger.info("Document %s replaced: %d chunks embedded", updated.id, count)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Document replace processing failed for %s", updated.id)
        updated.processing_status = PROCESSING_FAILED
        updated.processing_error = str(exc)[:1000]
    repo.update(updated)
    db.refresh(updated)
    return _document_to_out(updated)


@router.delete("/documents/{doc_id}", dependencies=[Depends(require_role(["Administrator"]))])
def delete_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    file_path = doc.file_path
    repo.delete(doc)
    delete_file(file_path)
    AuditLogRepository(db).create(
        AuditLog(
            id=uuid4(), user_id=current_user.id, action="delete_document",
            entity_type="knowledge_document", entity_id=doc_id,
            metadata_={"title": doc.title},
            timestamp=datetime.now(timezone.utc),
        )
    )
    return {"message": "Document deleted"}


@router.post("/documents/{doc_id}/approve", dependencies=[Depends(require_role(["Administrator"]))])
def approve_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    doc.status = "APPROVED"
    doc.approved_by_id = current_user.id
    doc.approved_at = datetime.now(timezone.utc)
    repo.update(doc)
    if doc.content:
        RAGService(db=db).ingest_document(doc, doc.content)
    return {"message": "Document approved"}


@router.post("/documents/{doc_id}/reject", dependencies=[Depends(require_role(["Administrator"]))])
def reject_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    doc.status = "REJECTED"
    repo.update(doc)
    return {"message": "Document rejected"}


@router.get("/documents/{doc_id}/chunks", response_model=List[KnowledgeChunkOut],
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent"]))])
def list_chunks(doc_id: str, db: Session = Depends(get_db)):
    repo = KnowledgeChunkRepository(db)
    return repo.get_by_document(uuid.UUID(doc_id))


@router.post("/search", response_model=List[KnowledgeSearchResult],
             dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def search_knowledge(req: KnowledgeSearchRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    rag = RAGService(db=db)
    results = rag.semantic_search(
        req.query, limit=req.limit, threshold=0.3,
        product_id=None, product_name=None,
    )
    return [KnowledgeSearchResult(**r) for r in results]
