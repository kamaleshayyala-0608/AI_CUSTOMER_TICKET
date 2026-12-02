from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
import uuid


class CustomerBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    account_status: Optional[str] = "active"


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    account_status: Optional[str] = None


class CustomerOut(CustomerBase):
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CustomerProfile(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: Optional[str] = None
    account_status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
