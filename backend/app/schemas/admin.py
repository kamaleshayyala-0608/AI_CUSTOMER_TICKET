import uuid
from datetime import datetime

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    metadata_: dict | None = None
    timestamp: datetime | None = None
    ip_address: str | None = None

    class Config:
        from_attributes = True


class SystemSettings(BaseModel):
    key: str
    value: str
