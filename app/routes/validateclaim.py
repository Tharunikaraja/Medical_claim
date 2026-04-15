# app/routes/validateclaim.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from app.database import get_db
from app.models.claim import Claim
from app.utils.security import get_current_user

router = APIRouter(prefix="/validate-claim", tags=["Validate Claim"])


# -------------------------------
# REQUIRED FIELDS
# -------------------------------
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


# -------------------------------
# SAFE INTEGER CONVERSION
# -------------------------------
def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


# -------------------------------
# FRAUD RISK CALCULATION
# -------------------------------
def calculate_risk(structured_data: dict):

    score = 0
    flags = []

    total_amount = to_int(structured_data.get("total_amount"))

    if total_amount > 100000:
        score += 10
        flags.append("High claim amount")

    charges = [
        "room_charges",
        "surgery_charges",
        "lab_charges",
        "medication_charges",
        "doctor_consultation_charges"
    ]

    for field in charges:

        value = to_int(structured_data.get(field))

        if value > 50000:
            score += 5
            flags.append(f"High {field.replace('_',' ')}")

    for field in REQUIRED_FIELDS:

        if field not in structured_data or structured_data[field] in [None, "", "null"]:
            score += 2
            flags.append(f"Missing {field}")

    return score, flags
 

# -------------------------------
# MOCK POLICY DATA
# (replace later with DB policy)
# -------------------------------
def get_patient_policy():

    return {
        "room_limit": 5000,
        "surgery_limit": 30000,
        "lab_limit": 5000,
        "medication_limit": 10000,
        "co_pay": 0.1
    }


# -------------------------------
# POLICY COVERAGE VALIDATION
# -------------------------------
def validate_policy(structured_data: dict, policy: dict):

    coverage_summary = []

    items = [
        ("room_charges", policy["room_limit"]),
        ("surgery_charges", policy["surgery_limit"]),
        ("lab_charges", policy["lab_limit"]),
        ("medication_charges", policy["medication_limit"]),
        ("doctor_consultation_charges", None)
    ]

    for item, limit in items:

        claimed = to_int(structured_data.get(item))
        eligible = claimed

        if limit:
            eligible = min(claimed, limit)

        # apply co-pay
        eligible = eligible * (1 - policy["co_pay"])

        status = "Covered"

        if eligible < claimed:
            status = "Partial"

        coverage_summary.append({
            "item": item,
            "claimed_amount": claimed,
            "eligible_amount": round(eligible, 2),
            "status": status
        })

    return coverage_summary


# -------------------------------
# VALIDATE CLAIM
# -------------------------------
@router.post("/{claim_id}")
def validate_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    if current_user["role"] not in ["staff", "insurer"]:
        raise HTTPException(status_code=403, detail="Only staff or insurer can validate claims")

    claim = db.query(Claim).filter(Claim.id == claim_id).first()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if claim.status != "submitted":
        raise HTTPException(status_code=400, detail="Claim must be submitted before validation")

    if not claim.structured_data:
        raise HTTPException(status_code=400, detail="No structured data available for validation")

    structured_data = json.loads(claim.structured_data)

    # -------------------------------
    # FRAUD RISK
    # -------------------------------
    risk_score, flags = calculate_risk(structured_data)

    # -------------------------------
    # POLICY VALIDATION
    # -------------------------------
    policy = get_patient_policy()

    coverage_summary = validate_policy(structured_data, policy)

    # -------------------------------
    # DECISION
    # -------------------------------
    if risk_score >= 20:
        decision = "HIGH RISK - REVIEW REQUIRED"

    elif risk_score >= 10:
        decision = "PENDING REVIEW"

    else:
        decision = "APPROVED"

    claim.final_status = decision

    db.commit()

    return {

        "claim_id": claim_id,

        "decision": decision,

        "risk_score": risk_score,

        "fraud_probability":
            "LOW" if risk_score < 10
            else "MEDIUM" if risk_score < 20
            else "HIGH",

        "flags": flags,

        "coverage_summary": coverage_summary,

        "structured_data": structured_data
    }