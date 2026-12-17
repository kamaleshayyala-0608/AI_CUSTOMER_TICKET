import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: uuid.UUID
    type: str
    title: str
    content: Optional[str] = None
    ticket_id: Optional[uuid.UUID] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UnreadCountOut(BaseModel):
    count: int


class NotificationMarkRead(BaseModel):
    notification_ids: List[str]


class NotificationCreate(BaseModel):
    user_id: Optional[str] = None
    customer_id: Optional[str] = None
    ticket_id: Optional[str] = None
    type: str
    title: str
    content: Optional[str] = None
