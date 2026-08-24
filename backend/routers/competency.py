"""Competency router — profile, gaps, and competency updates."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserCompetency, Competency, CompetencyDomain, RoleCompetencyRequirement
from backend.dependencies import get_current_user
from backend.services.competency_engine import set_baseline_competencies, get_skill_readiness_score
from backend.services.gap_analysis import compute_gaps, get_top_gaps

router = APIRouter(prefix="/api/competencies", tags=["competencies"])


class BaselineRequest(BaseModel):
    scores: Dict[str, float]  # {competency_name: score}


@router.post("/baseline")
def submit_baseline(
    req: BaselineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    results = set_baseline_competencies(db, current_user.id, req.scores)
    current_user.baseline_completed = True
    db.commit()
    return {"success": True, "competencies_updated": len(results), "results": results}


@router.get("/me")
def get_my_competencies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user_comps = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id).all()

    result = []
    for uc in user_comps:
        comp = uc.competency
        domain = comp.domain if comp else None
        result.append({
            "competency_id": uc.competency_id,
            "competency_name": comp.name if comp else "Unknown",
            "domain": domain.name if domain else "Unknown",
            "domain_color": domain.color if domain else "#3B82F6",
            "current_level": round(uc.current_level, 1),
            "confidence_score": round(uc.confidence_score, 2),
            "evidence_count": uc.evidence_count,
            "is_emerging": comp.is_emerging if comp else False
        })
    return result


@router.get("/gaps")
def get_my_gaps(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.job_role_id:
        return {"gaps": [], "readiness_score": 0, "message": "No role assigned. Complete onboarding first."}

    user_comps = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id).all()
    role_reqs = (db.query(RoleCompetencyRequirement)
                 .filter(RoleCompetencyRequirement.role_id == current_user.job_role_id)
                 .all())

    gaps = compute_gaps(user_comps, role_reqs)
    readiness = get_skill_readiness_score(user_comps, role_reqs)
    top = get_top_gaps(gaps, 5)

    return {
        "readiness_score": readiness,
        "total_gaps": len([g for g in gaps if g["gap"] > 0]),
        "critical_count": len([g for g in gaps if g["gap_classification"] == "CRITICAL"]),
        "high_count": len([g for g in gaps if g["gap_classification"] == "HIGH"]),
        "top_gaps": top,
        "all_gaps": gaps
    }


@router.get("/framework")
def get_framework(db: Session = Depends(get_db)):
    domains = db.query(CompetencyDomain).all()
    result = []
    for domain in domains:
        comps = db.query(Competency).filter(Competency.domain_id == domain.id).all()
        result.append({
            "domain": domain.name,
            "color": domain.color,
            "competencies": [{"id": c.id, "name": c.name, "description": c.description, "is_emerging": c.is_emerging} for c in comps]
        })
    return result
