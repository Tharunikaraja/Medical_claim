# app/routes/claims_insurer.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.claim import Claim

router = APIRouter(prefix="/insurer", tags=["Insurer Actions"])

@router.post("/final-decision/{claim_id}")
def set_final_decision(claim_id: int, decision: str, db: Session = Depends(get_db)):
    """
    decision = "APPROVED", "REJECTED", or "PENDING"
    """
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    allowed_decisions = ["APPROVED", "REJECTED", "PENDING"]
    if decision not in allowed_decisions:
        raise HTTPException(status_code=400, detail="Invalid decision")

    # Define required fields for submission
    required_fields = [claim.title, claim.patient_id]
    if claim.status == "draft" and all(required_fields):
        claim.status = "submitted"

    claim.final_status = decision
    db.commit()

    return {
        "claim_id": claim_id,
        "status": claim.status,
        "final_status": claim.final_status,
        "allowed_decisions": allowed_decisions,
        "message": f"Insurer set final decision: {decision}"
    }