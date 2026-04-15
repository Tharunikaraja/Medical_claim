from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.schemas.user_schema import UserCreate, UserLogin, Token
from app.models.user import User
from app.database import get_db
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    bearer_scheme,
    get_current_user
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

# SIGNUP
@router.post("/signup", response_model=Token)
def signup(user_data: UserCreate, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(User.email == user_data.email).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    hashed_password = hash_password(user_data.password)

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        mobile_number=user_data.mobile_number,
        role=user_data.role,
        hashed_password=hashed_password
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # CREATE TOKEN WITH USER ID
    access_token = create_access_token({
        "user_id": new_user.id,
        "role": new_user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# LOGIN
@router.post("/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == user_data.email).first()

    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "user_id": user.id,
        "role": user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# PROTECTED TEST ROUTE
@router.get("/protected")
def protected_route(credentials=Depends(bearer_scheme)):

    token_data = decode_access_token(credentials.credentials)

    return {
        "message": "Protected route working",
        "user": token_data
    }

# -----------------------------
# GET MY PROFILE
# -----------------------------
@router.get("/my-profile")
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != "patient":
        raise HTTPException(status_code=403, detail="Only patients can access their profile")

    user = db.query(User).filter(User.id == current_user["user_id"]).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "mobile_number": user.mobile_number,
        "role": user.role
    }