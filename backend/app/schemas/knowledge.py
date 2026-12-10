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
    product_name: Optional[str] = Field(None, max_length=200)
    product_id: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    internal: Optional[bool] = False


class KnowledgeDocumentCreate(KnowledgeDocumentBase):
    pass


class KnowledgeDocumentUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    content: Optional[str] = None
    category: Optional[str] = None
    document_type: Optional[str] = None
    status: Optional[str] = None
    version: Optional[str] = None
    product_name: Optional[str] = Field(None, max_length=200)
    product_id: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    internal: Optional[bool] = None


class KnowledgeDocumentOut(KnowledgeDocumentBase):
    id: uuid.UUID
    file_path: Optional[str] = None
    original_filename: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    processing_status: Optional[str] = None
    processing_error: Optional[str] = None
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
