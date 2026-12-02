from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class KnowledgeDocumentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    content: Optional[str] = None
    category: Optional[str] = None
    document_type: Optional[str] = None
    status: str = "DRAFT"
    version: Optional[str] = "1.0"


class KnowledgeDocumentCreate(KnowledgeDocumentBase):
    pass


class KnowledgeDocumentUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    content: Optional[str] = None
    category: Optional[str] = None
    document_type: Optional[str] = None
    status: Optional[str] = None
    version: Optional[str] = None


class KnowledgeDocumentOut(KnowledgeDocumentBase):
    id: uuid.UUID
    file_path: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    created_by_id: Optional[uuid.UUID] = None
    approved_by_id: Optional[uuid.UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class KnowledgeChunkOut(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    content: str
    metadata_: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = 5


class KnowledgeSearchResult(BaseModel):
    content: str
    document_id: str
    document_title: str
    category: Optional[str] = None
    similarity: float
