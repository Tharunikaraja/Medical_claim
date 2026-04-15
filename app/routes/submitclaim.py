# app/routes/submitclaim.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, List
import os
import json

from app.database import get_db
from app.models.claim import Claim
from app.models.claim_document import ClaimDocument
from app.utils.ocr import extract_text_from_pdf, extract_text_from_image
from app.utils.ai_extractor import extract_medical_fields
from app.utils.security import get_current_user

router = APIRouter(prefix="/submit-claim", tags=["Submit Claim"])


# -----------------------------
# REQUIRED FIELDS
# -----------------------------
REQUIRED_FIELDS = [
    "patient_name",
    "patient_age",
    "patient_gender",
    "aadhaar_number",
    "hospital_name",
    "hospital_address",
    "doctor_name",
    "doctor_specialization",
    "diagnosis",
    "procedure_performed",
    "admission_date",
    "discharge_date",
    "bill_number",
    "bill_date",
    "total_amount",
    "room_charges",
    "surgery_charges",
    "lab_charges",
    "medication_charges",
    "doctor_consultation_charges"
]


# -----------------------------
# FIND MISSING FIELDS
# -----------------------------
def get_missing_fields(data: Dict) -> List[str]:

    missing = []

    for field in REQUIRED_FIELDS:
        if field not in data or data[field] in [None, "", "null"]:
            missing.append(field)

    return missing


# -----------------------------
# SUBMIT CLAIM
# -----------------------------
@router.post("/")
def submit_claim(data: Dict, db: Session = Depends(get_db)):
    """
    Endpoint to submit a claim. Validates required fields before submission.
    """
    missing_fields = get_missing_fields(data)

    if missing_fields:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Missing required fields.",
                "missing_fields": missing_fields
            }
        )

    # Retrieve the claim
    claim = db.query(Claim).filter(Claim.id == data.get("claim_id")).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if claim.status != "draft":
        raise HTTPException(status_code=400, detail="Claim is already submitted")

    # Update claim status to submitted
    claim.status = "submitted"
    db.commit()

    return {
        "message": "Claim submitted successfully.",
        "claim_id": claim.id,
        "status": claim.status
    }

@router.post("/{claim_id}")
def submit_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    print(f"\n🚀 SUBMIT CLAIM {claim_id}")

    claim = db.query(Claim).filter(Claim.id == claim_id).first()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    # Only patient who owns claim
    if current_user["role"] != "patient" or claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Claim already submitted
    if claim.status != "draft":
        return {
            "message": "Claim already submitted",
            "status": claim.status
        }

    # -----------------------------
    # FETCH DOCUMENTS
    # -----------------------------
    documents = db.query(ClaimDocument).filter(
        ClaimDocument.claim_id == claim_id
    ).all()

    if not documents:
        raise HTTPException(status_code=400, detail="No documents uploaded")

    combined_text = ""

    # -----------------------------
    # OCR TEXT EXTRACTION
    # -----------------------------
    for doc in documents:

        if not os.path.exists(doc.file_path):
            print(f"Missing file: {doc.file_name}")
            continue

        try:

            if doc.file_path.lower().endswith(".pdf"):
                text = extract_text_from_pdf(doc.file_path)

            else:
                text = extract_text_from_image(doc.file_path)

            doc.ocr_text = text
            combined_text += text + "\n"

        except Exception as e:
            print(f"OCR ERROR ({doc.file_name}) :", str(e))

    db.commit()

    if not combined_text.strip():
        return {
            "status": "failed",
            "message": "OCR could not extract text from documents"
        }

    # -----------------------------
    # AI STRUCTURED EXTRACTION
    # -----------------------------
    print("🧠 Extracting medical fields...")

    structured_data = extract_medical_fields(combined_text)

    if not structured_data:
        return {
            "status": "failed",
            "message": "AI extraction failed"
        }

    print("🤖 Extracted Data:", structured_data)

    # Save extracted data
    claim.structured_data = json.dumps(structured_data)

    # -----------------------------
    # CHECK MISSING FIELDS
    # -----------------------------
    missing_fields = get_missing_fields(structured_data)

    if missing_fields:

        db.commit()

        return {
            "status": "draft",
            "message": "Claim not submitted. Missing required fields.",
            "missing_fields": missing_fields,
            "structured_data": structured_data
        }

    # -----------------------------
    # CLAIM SUBMITTED
    # -----------------------------
    claim.status = "submitted"

    db.commit()

    print(f"✅ CLAIM {claim_id} SUBMITTED")

    return {
        "status": "submitted",
        "message": "Claim submitted successfully. Ready for validation.",
        "structured_data": structured_data
    }