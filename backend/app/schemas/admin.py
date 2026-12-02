from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class AuditLogOut(BaseModel):
    id: str
    user_id: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    metadata_: Optional[dict] = None
    timestamp: Optional[datetime] = None
    ip_address: Optional[str] = None

    class Config:
        from_attributes = True


class SystemSettings(BaseModel):
    key: str
    value: str
