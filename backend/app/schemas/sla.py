from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid


class SLARuleBase(BaseModel):
    priority_id: uuid.UUID
    response_target_minutes: int
    resolution_target_minutes: int
    escalation_threshold_minutes: Optional[int] = None


class SLARuleCreate(SLARuleBase):
    pass


class SLARuleUpdate(BaseModel):
    response_target_minutes: Optional[int] = None
    resolution_target_minutes: Optional[int] = None
    escalation_threshold_minutes: Optional[int] = None
    is_active: Optional[bool] = None


class SLARuleOut(SLARuleBase):
    id: uuid.UUID
    priority_name: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SLARecordOut(BaseModel):
    id: uuid.UUID
    ticket_id: uuid.UUID
    response_deadline: Optional[datetime] = None
    resolution_deadline: Optional[datetime] = None
    first_response_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    sla_status: str
    breach_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SLACalculateRequest(BaseModel):
    ticket_id: str
