from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
import uuid
from datetime import datetime

from app.database import get_db
from app.models.claim import Claim
from app.models.claim_document import ClaimDocument
from app.utils.security import get_current_user

router = APIRouter(prefix="/claims", tags=["Claims"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# -----------------------------
# CREATE CLAIM (Patient only)
# -----------------------------
@router.post("/")
def create_claim(
    title: str = Form(...),
    description: str = Form(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != "patient":
        raise HTTPException(status_code=403, detail="Only patients can create claims")

    claim = Claim(
        title=title,
        description=description,
        status="draft",
        patient_id=current_user["user_id"],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    db.add(claim)
    db.commit()
    db.refresh(claim)

    return {
        "message": "Claim created successfully",
        "claim_id": claim.id,
        "status": claim.status
    }


# -----------------------------
# ADD DOCUMENTS
# -----------------------------
@router.post("/add-document/{claim_id}")
async def add_documents(
    claim_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if current_user["role"] != "patient" or claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    uploaded_files = []

    for file in files:
        unique_name = f"{uuid.uuid4()}_{file.filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_name)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        doc = ClaimDocument(
            claim_id=claim_id,
            file_name=file.filename,
            file_path=file_path
        )
        db.add(doc)
        uploaded_files.append(file.filename)

    db.commit()

    return {
        "message": "Documents uploaded successfully",
        "files": uploaded_files
    }


# -----------------------------
# GET ALL CLAIMS (Role-aware)
# -----------------------------
@router.get("/")
def get_all_claims(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] == "patient":
        claims = db.query(Claim).filter(
            Claim.patient_id == current_user["user_id"]
        ).all()

    elif current_user["role"] in ["staff", "insurer"]:
        claims = db.query(Claim).all()

    else:
        raise HTTPException(status_code=403, detail="Access forbidden")

    return claims


# -----------------------------
# GET MY CLAIMS (Patient only)
# -----------------------------
@router.get("/my-claims")
def get_my_claims(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != "patient":
        raise HTTPException(status_code=403, detail="Only patients can access their claims")

    claims = db.query(Claim).filter(
        Claim.patient_id == current_user["user_id"]
    ).all()

    return claims


# -----------------------------
# GET CLAIM BY ID
# -----------------------------
@router.get("/{claim_id}")
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if current_user["role"] == "patient" and claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Staff and insurer can see any claim
    if current_user["role"] not in ["patient", "staff", "insurer"]:
        raise HTTPException(status_code=403, detail="Access forbidden")

    return claim


# -----------------------------
# DOWNLOAD DOCUMENT
# -----------------------------
@router.get("/documents/{document_id}")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    doc = db.query(ClaimDocument).filter(
        ClaimDocument.id == document_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    claim = db.query(Claim).filter(Claim.id == doc.claim_id).first()

    if current_user["role"] == "patient" and claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Staff and insurer can download any document
    if current_user["role"] not in ["patient", "staff", "insurer"]:
        raise HTTPException(status_code=403, detail="Access forbidden")

    return FileResponse(
        doc.file_path,
        filename=doc.file_name
    )


# -----------------------------
# DELETE CLAIM (Patient only)
# -----------------------------
@router.delete("/{claim_id}")
def delete_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if current_user["role"] != "patient" or claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    documents = db.query(ClaimDocument).filter(
        ClaimDocument.claim_id == claim_id
    ).all()
    for doc in documents:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        db.delete(doc)

    db.delete(claim)
    db.commit()
    return {"message": "Claim deleted successfully"}


# -----------------------------
# DELETE DOCUMENT (Patient only)
# -----------------------------
@router.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    doc = db.query(ClaimDocument).filter(
        ClaimDocument.id == document_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    claim = db.query(Claim).filter(Claim.id == doc.claim_id).first()

    if current_user["role"] != "patient" or claim.patient_id != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not allowed")

    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully"}