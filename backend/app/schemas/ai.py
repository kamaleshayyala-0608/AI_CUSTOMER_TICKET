from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None


class KnowledgeSource(BaseModel):
    document_id: str
    title: str
    category: Optional[str] = None
    content_snippet: Optional[str] = None


class AIClassification(BaseModel):
    category: Optional[str] = None
    priority: Optional[str] = None
    summary: Optional[str] = None
    troubleshooting_steps: Optional[List[str]] = []
    raw: Optional[str] = None


class ChatMessageResponse(BaseModel):
    message: str
    conversation_id: str
    message_id: str
    sources: List[KnowledgeSource] = []
    escalation_suggested: bool = False
    escalation_reason: Optional[str] = None
    classification: Optional[AIClassification] = None
    identified_product: Optional[dict] = None


class ConversationOut(BaseModel):
    id: str
    customer_id: str
    title: Optional[str] = None
    status: str
    escalated: bool
    ticket_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    sources: Optional[List[dict]] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AIFeedbackRequest(BaseModel):
    conversation_id: str
    message_id: Optional[str] = None
    helpful: bool
    resolved: Optional[bool] = None
    comment: Optional[str] = None


class TicketDraftFromAI(BaseModel):
    subject: str
    description: str
    suggested_category: Optional[str] = None
    suggested_priority: Optional[str] = None
    conversation_id: str
    ai_summary: Optional[str] = None
    escalation_reason: Optional[str] = None
    product_name: Optional[str] = Field(None, max_length=200)
    product_id: Optional[str] = Field(None, max_length=100)
