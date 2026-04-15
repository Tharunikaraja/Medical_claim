# D:\genai\backend\app\schemas\claim_schema.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ClaimBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: Optional[str]

class ClaimCreate(ClaimBase):
    pass

class ClaimUpdate(BaseModel):
    title: Optional[str]
    description: Optional[str]
    status: Optional[str]  # only admin can change later

class ClaimResponse(ClaimBase):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True