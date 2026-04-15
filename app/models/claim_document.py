# D:\genai\backend\app\models\claim_document.py
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.claim import Claim
from sqlalchemy import Text
class ClaimDocument(Base):
    __tablename__ = "claim_documents"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"))
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    ocr_text=Column(Text,nullable=True)
    claim = relationship("Claim", back_populates="documents")