"""Auth router — register, login, and session."""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserRole, AuditLog
from backend.dependencies import create_access_token, get_current_user
from backend.config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "EMPLOYEE"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    designation: str | None = None
    department: str | None = None
    division: str | None = None
    job_role_id: int | None = None
    domain_of_work: str | None = None
    current_assignment: str | None = None
    years_experience: int | None = None
    education: str | None = None
    preferred_language: str | None = None
    career_aspiration: str | None = None
    onboarding_completed: bool
    baseline_completed: bool

    class Config:
        from_attributes = True


@router.post("/register", status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    role_enum = UserRole.EMPLOYEE
    try:
        role_enum = UserRole(req.role.upper())
    except ValueError:
        pass

    user = User(
        name=req.name,
        email=req.email,
        hashed_password=pwd_context.hash(req.password),
        role=role_enum,
        onboarding_completed=False,
        baseline_completed=False
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer", "user": UserResponse.model_validate(user)}


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not pwd_context.verify(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated")

    token = create_access_token({"sub": str(user.id)}, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    # Audit log
    log = AuditLog(user_id=user.id, action="LOGIN", resource="auth", details={"email": user.email})
    db.add(log)
    db.commit()

    return {"access_token": token, "token_type": "bearer", "user": UserResponse.model_validate(user)}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
