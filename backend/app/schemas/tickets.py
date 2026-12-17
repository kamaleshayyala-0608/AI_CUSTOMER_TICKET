from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class TicketCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: Optional[bool] = True


class TicketCategoryCreate(TicketCategoryBase):
    pass


class TicketCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class TicketCategoryOut(TicketCategoryBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TicketPriorityBase(BaseModel):
    name: str
    level: int
    description: Optional[str] = None
    is_active: Optional[bool] = True


class TicketPriorityCreate(TicketPriorityBase):
    pass


class TicketPriorityUpdate(BaseModel):
    name: Optional[str] = None
    level: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class TicketPriorityOut(TicketPriorityBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TicketStatusBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: Optional[bool] = True


class TicketStatusCreate(TicketStatusBase):
    pass


class TicketStatusUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class TicketStatusOut(TicketStatusBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TicketBase(BaseModel):
    subject: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    category_id: Optional[str] = None
    priority_id: Optional[str] = None
    product_name: Optional[str] = Field(None, max_length=200)
    product_id: Optional[str] = Field(None, max_length=100)


class TicketCreate(TicketBase):
    pass


class TicketUpdate(BaseModel):
    subject: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    category_id: Optional[str] = None
    priority_id: Optional[str] = None


class TicketCommentBase(BaseModel):
    content: str = Field(..., min_length=1)
    is_internal: Optional[bool] = False


class TicketCommentCreate(TicketCommentBase):
    pass


class TicketCommentOut(TicketCommentBase):
    id: uuid.UUID
    ticket_id: uuid.UUID
    author_id: Optional[uuid.UUID] = None
    author_type: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TicketAttachmentOut(BaseModel):
    id: uuid.UUID
    ticket_id: uuid.UUID
    original_filename: str
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AgentOut(BaseModel):
    id: uuid.UUID
    name: Optional[str] = None
    email: Optional[str] = None
    is_available: Optional[bool] = None

    class Config:
        from_attributes = True


class TicketOut(TicketBase):
    id: uuid.UUID
    ticket_number: str
    customer_id: uuid.UUID
    status_id: Optional[uuid.UUID] = None
    assigned_agent_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    priority_id: Optional[uuid.UUID] = None
    ai_summary: Optional[str] = None
    suggested_category: Optional[str] = None
    suggested_priority: Optional[str] = None
    sla_status: Optional[str] = None
    first_response_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    status: Optional[TicketStatusOut] = None
    assigned_agent: Optional[AgentOut] = None
    source: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    category: Optional[TicketCategoryOut] = None
    priority: Optional[TicketPriorityOut] = None
    comments: List[TicketCommentOut] = []
    attachments: List[TicketAttachmentOut] = []

    class Config:
        from_attributes = True


class TicketAssign(BaseModel):
    agent_id: str


class TicketStatusChange(BaseModel):
    status_id: str
    reason: Optional[str] = None


class TicketListFilter(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    agent: Optional[str] = None
    customer: Optional[str] = None
    sla_state: Optional[str] = None
    search: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    page: int = 1
    page_size: int = 20
