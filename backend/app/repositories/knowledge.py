from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from app.models import KnowledgeDocument, KnowledgeChunk


class KnowledgeDocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, doc_id: UUID) -> Optional[KnowledgeDocument]:
        return self.db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        category: Optional[str] = None,
        product_id: Optional[str] = None,
        product_name: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[KnowledgeDocument]:
        query = self.db.query(KnowledgeDocument)
        if status:
            query = query.filter(KnowledgeDocument.status == status)
        if category:
            query = query.filter(KnowledgeDocument.category == category)
        if product_id:
            query = query.filter(KnowledgeDocument.product_id == product_id)
        if product_name:
            query = query.filter(KnowledgeDocument.product_name.ilike(f"%{product_name}%"))
        if search:
            query = query.filter(KnowledgeDocument.title.ilike(f"%{search}%"))
        return query.offset(skip).limit(limit).all()

    def get_approved(self) -> List[KnowledgeDocument]:
        return self.db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "APPROVED").all()

    def exists_by_title_and_product(self, title: str, product_id: Optional[str] = None) -> bool:
        query = self.db.query(KnowledgeDocument).filter(KnowledgeDocument.title == title)
        if product_id:
            query = query.filter(KnowledgeDocument.product_id == product_id)
        return query.first() is not None

    def create(self, doc: KnowledgeDocument) -> KnowledgeDocument:
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def update(self, doc: KnowledgeDocument) -> KnowledgeDocument:
        self.db.commit()
        self.db.refresh(doc)
        return doc


class KnowledgeChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_document(self, doc_id: UUID) -> List[KnowledgeChunk]:
        return self.db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == doc_id).all()

    def create(self, chunk: KnowledgeChunk) -> KnowledgeChunk:
        self.db.add(chunk)
        self.db.commit()
        self.db.refresh(chunk)
        return chunk

    def delete_by_document(self, doc_id: UUID) -> None:
        self.db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == doc_id).delete()
        self.db.commit()
