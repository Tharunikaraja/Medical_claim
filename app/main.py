from fastapi import FastAPI
from app.database import engine, Base
from app.models import user, claim, claim_document

from app.routes.auth import router as auth_router
from app.routes.claims import router as claims_router
from app.routes.submitclaim import router as submit_router
from app.routes.validateclaim import router as validate_router
 
from app.routes.claims_insurer import router as insurer_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Mediclaim Backend",
    description="API for patient authentication and claims processing",
    version="1.0.0"
)

# Create tables
Base.metadata.create_all(bind=engine)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router)
app.include_router(claims_router)

# Submit Claim
app.include_router(submit_router)

# Validate Claim
app.include_router(validate_router)


# Insurer Actions
app.include_router(insurer_router)

@app.get("/")
def root():
    return {"message": "Welcome to Mediclaim Backend"}