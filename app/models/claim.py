# app/models/claim.py
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
from app.models.user import User

class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    title = Column(String, nullable=False)
    description = Column(String, nullable=True)

    # Workflow: draft → submitted → validated → approved/rejected
    status = Column(String, default="draft")

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Store AI extracted JSON as text
    structured_data = Column(Text, nullable=True)

    # Relationships
    documents = relationship("ClaimDocument", back_populates="claim", cascade="all, delete-orphan")
    patient = relationship("User")
    final_status=Column(String, nullable=False,default="pending")