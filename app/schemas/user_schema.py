from pydantic import BaseModel, EmailStr, Field

# Request model for signup
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    mobile_number: str = Field(..., pattern=r'^\d{10}$')  # <-- pattern instead of regex
    role: str = Field(..., pattern=r'^(patient|staff|agent)$')
    password: str = Field(..., min_length=6)

# Request model for login
class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)

# Response model for token
class Token(BaseModel):
    access_token: str
    token_type: str