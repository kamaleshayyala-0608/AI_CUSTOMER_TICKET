import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.knowledge import KnowledgeDocumentRepository, KnowledgeChunkRepository
from app.models import KnowledgeDocument, KnowledgeChunk, User
from app.schemas.knowledge import (
    KnowledgeDocumentCreate, KnowledgeDocumentOut, KnowledgeDocumentUpdate,
    KnowledgeChunkOut, KnowledgeSearchRequest, KnowledgeSearchResult,
)
from app.services.rag_service import RAGService
from app.services.embedding_service import EmbeddingService

router = APIRouter()


@router.get("/documents", response_model=List[KnowledgeDocumentOut], dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def list_documents(
    status: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = KnowledgeDocumentRepository(db)
    # Customers only see approved
    if current_user.role and current_user.role.name == "Customer":
        status = "APPROVED"
    docs = repo.get_all(skip=(page - 1) * page_size, limit=page_size, status=status, category=category, search=search)
    return docs


@router.get("/documents/{doc_id}", response_model=KnowledgeDocumentOut,
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def get_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if current_user.role and current_user.role.name == "Customer" and doc.status != "APPROVED":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not approved")
    return doc


@router.post("/documents", response_model=KnowledgeDocumentOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def create_document(doc_in: KnowledgeDocumentCreate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = KnowledgeDocument(
        id=uuid.uuid4(), title=doc_in.title, content=doc_in.content, category=doc_in.category,
        document_type=doc_in.document_type, status=doc_in.status, version=doc_in.version or "1.0",
        created_by_id=current_user.id,
    )
    created = repo.create(doc)
    # If approved and has content, ingest chunks
    if created.status == "APPROVED" and created.content:
        RAGService(db=db).ingest_document(created, created.content)
    return created


@router.patch("/documents/{doc_id}", response_model=KnowledgeDocumentOut,
              dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def update_document(doc_id: str, doc_in: KnowledgeDocumentUpdate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    data = doc_in.model_dump(exclude_unset=True)
    if data.get("status") == "APPROVED" and (current_user.role.name if current_user.role else None) != "Administrator":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Administrators may approve documents")
    if data.get("status") == "APPROVED":
        from datetime import datetime, timezone
        doc.approved_by_id = current_user.id
        doc.approved_at = datetime.now(timezone.utc)
    for field, value in data.items():
        setattr(doc, field, value)
    updated = repo.update(doc)
    # Re-ingest if approved and content changed
    if updated.status == "APPROVED" and updated.content:
        RAGService(db=db).ingest_document(updated, updated.content)
    return updated


@router.post("/documents/{doc_id}/approve", dependencies=[Depends(require_role(["Administrator"]))])
def approve_document(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = KnowledgeDocumentRepository(db)
    doc = repo.get_by_id(uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    from datetime import datetime, timezone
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
    results = rag.semantic_search(req.query, limit=req.limit, threshold=0.3)
    # Customers only: already filtered to approved in RAGService
    return [KnowledgeSearchResult(**r) for r in results]
