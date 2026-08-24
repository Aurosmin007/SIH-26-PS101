"""Recommendations and learning path router."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserCompetency, Course, LearningActivity, RoleCompetencyRequirement, JobRole, LearningStatus, CourseProvider
from backend.dependencies import get_current_user
from backend.services.gap_analysis import compute_gaps
from backend.services.recommendation_engine import generate_recommendations, generate_learning_path
from backend.services.igot.client import get_igot_client
from backend.services.nssta.catalog import get_recommendations_for_gaps

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/recommendations")
def get_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.job_role_id:
        return {"recommendations": [], "nssta": [], "igot_status": {}}

    user_comps = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id).all()
    role_reqs = db.query(RoleCompetencyRequirement).filter(
        RoleCompetencyRequirement.role_id == current_user.job_role_id
    ).all()
    gaps = compute_gaps(user_comps, role_reqs)

    completed_ids = [
        la.external_course_id for la in
        db.query(LearningActivity).filter(
            LearningActivity.user_id == current_user.id,
            LearningActivity.status == LearningStatus.COMPLETED
        ).all()
    ]

    igot_client = get_igot_client()
    all_courses = igot_client.get_courses()
    igot_status = igot_client.get_status()

    recs = generate_recommendations(
        gaps=gaps, all_courses=all_courses,
        completed_course_ids=completed_ids,
        career_aspiration=current_user.career_aspiration or "",
        department=current_user.department or ""
    )

    role_obj = db.query(JobRole).filter(JobRole.id == current_user.job_role_id).first()
    nssta_recs = get_recommendations_for_gaps(gaps, role_name=role_obj.name if role_obj else "")

    return {
        "igot_status": igot_status,
        "recommendations": [{
            "course": r["course"],
            "score": r["score"],
            "why": r["why"],
            "gap": r["primary_gap"]
        } for r in recs],
        "nssta_programmes": [{
            "programme": r["programme"],
            "score": r["score"]
        } for r in nssta_recs]
    }


@router.get("/learning-path")
def get_learning_path(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.job_role_id:
        return {"path": []}

    user_comps = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id).all()
    role_reqs = db.query(RoleCompetencyRequirement).filter(
        RoleCompetencyRequirement.role_id == current_user.job_role_id
    ).all()
    gaps = compute_gaps(user_comps, role_reqs)

    completed_ids = [
        la.external_course_id for la in
        db.query(LearningActivity).filter(
            LearningActivity.user_id == current_user.id,
            LearningActivity.status == LearningStatus.COMPLETED
        ).all()
    ]

    igot_client = get_igot_client()
    all_courses = igot_client.get_courses()
    recs = generate_recommendations(gaps, all_courses, completed_ids, current_user.career_aspiration or "")
    path = generate_learning_path(recs)
    return {"path": path, "total_steps": len(path)}
