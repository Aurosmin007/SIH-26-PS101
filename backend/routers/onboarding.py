"""Onboarding router — profile setup, role & domain-aware selection."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, JobRole
from backend.dependencies import get_current_user
from backend.domains import MOSPI_DOMAINS

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


class ProfileRequest(BaseModel):
    name: Optional[str] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    division: Optional[str] = None
    job_role_name: Optional[str] = None
    domain_of_work: Optional[str] = None
    current_assignment: Optional[str] = None
    years_experience: Optional[int] = None
    education: Optional[str] = None
    preferred_language: Optional[str] = "en"
    career_aspiration: Optional[str] = None


@router.post("/profile")
def save_profile(
    req: ProfileRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if req.name:
        current_user.name = req.name
    if req.designation:
        current_user.designation = req.designation
    if req.department:
        current_user.department = req.department
    if req.division:
        current_user.division = req.division
    if req.domain_of_work:
        current_user.domain_of_work = req.domain_of_work
    if req.current_assignment:
        current_user.current_assignment = req.current_assignment
    if req.years_experience is not None:
        current_user.years_experience = req.years_experience
    if req.education:
        current_user.education = req.education
    if req.preferred_language:
        current_user.preferred_language = req.preferred_language
    if req.career_aspiration:
        current_user.career_aspiration = req.career_aspiration

    # Resolve role
    if req.job_role_name:
        role = db.query(JobRole).filter(JobRole.name == req.job_role_name).first()
        if role:
            current_user.job_role_id = role.id

    current_user.onboarding_completed = True
    db.commit()
    return {"success": True, "message": "Profile saved successfully."}


@router.get("/roles")
def get_roles(db: Session = Depends(get_db)):
    roles = db.query(JobRole).all()
    return [{"id": r.id, "name": r.name, "description": r.description, "level": r.level, "department": r.department} for r in roles]


@router.get("/domains")
def get_domains():
    return MOSPI_DOMAINS
