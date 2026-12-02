from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class NotificationOut(BaseModel):
    id: str
    type: str
    title: str
    content: Optional[str] = None
    is_read: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class NotificationMarkRead(BaseModel):
    notification_ids: List[str]


class NotificationCreate(BaseModel):
    user_id: Optional[str] = None
    customer_id: Optional[str] = None
    type: str
    title: str
    content: Optional[str] = None
