"""iGOT integration router."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, Course, LearningActivity, LearningStatus, CourseProvider, Assessment, AssessmentType, AuditLog
from backend.dependencies import get_current_user
from backend.services.igot.client import get_igot_client
from backend.services.competency_engine import update_competency_from_assessment

router = APIRouter(prefix="/api/igot", tags=["igot"])


@router.get("/status")
def igot_status():
    client = get_igot_client()
    return client.get_status()


@router.post("/sync-courses")
def sync_igot_courses(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    client = get_igot_client()
    courses = client.get_courses()
    synced = 0
    for c in courses:
        existing = db.query(Course).filter(Course.external_course_id == c["id"]).first()
        if not existing:
            course = Course(
                external_course_id=c["id"], provider=CourseProvider.IGOT,
                title=c["title"], description=c.get("description", ""),
                learning_outcomes=c.get("learning_outcomes", []),
                competency_tags=c.get("competency_tags", []),
                tags=c.get("tags", []),
                difficulty=c.get("difficulty", "Intermediate"),
                duration=c.get("duration", ""),
                course_url=c.get("course_url", "https://igotkarmayogi.gov.in/"),
                launch_url=c.get("launch_url", "https://igotkarmayogi.gov.in/"),
                mode=c.get("mode", "Online"), source=client.mode,
                last_synced_at=datetime.utcnow()
            )
            db.add(course)
            synced += 1
    db.commit()
    return {"synced": synced, "mode": client.mode}


@router.post("/courses/{course_id}/launch")
def launch_course(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    client = get_igot_client()
    launch_info = client.get_launch_url(course_id, current_user.email)

    # Record launch as learning activity
    course = db.query(Course).filter(Course.external_course_id == course_id).first()
    if course:
        existing = db.query(LearningActivity).filter(
            LearningActivity.user_id == current_user.id,
            LearningActivity.external_course_id == course_id
        ).first()
        if not existing:
            la = LearningActivity(
                user_id=current_user.id, course_id=course.id,
                external_course_id=course_id, status=LearningStatus.ENROLLED,
                started_at=datetime.utcnow()
            )
            db.add(la)
            db.commit()

    log = AuditLog(user_id=current_user.id, action="COURSE_LAUNCH", resource=course_id)
    db.add(log)
    db.commit()
    return launch_info


@router.post("/complete-and-assess")
def complete_and_assess(
    data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record course completion and update competency from post-course assessment score."""
    course_id = data.get("course_id")
    assessment_score = data.get("assessment_score", 0)
    competency_tags = data.get("competency_tags", [])

    # Update learning activity
    la = db.query(LearningActivity).filter(
        LearningActivity.user_id == current_user.id,
        LearningActivity.external_course_id == course_id
    ).first()
    if la:
        la.status = LearningStatus.COMPLETED
        la.progress = 100.0
        la.completed_at = datetime.utcnow()

    # Update competencies based on assessment score
    updates = []
    for comp_name in competency_tags:
        u = update_competency_from_assessment(db, current_user.id, comp_name, float(assessment_score), "post_course")
        if u:
            updates.append(u)

    log = AuditLog(user_id=current_user.id, action="COURSE_COMPLETED", resource=course_id, details={"score": assessment_score})
    db.add(log)
    db.commit()

    return {"success": True, "competency_updates": updates}


@router.get("/learning-history")
def learning_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    activities = db.query(LearningActivity).filter(LearningActivity.user_id == current_user.id).all()
    result = []
    for la in activities:
        course = la.course
        result.append({
            "id": la.id,
            "course_id": la.external_course_id,
            "title": course.title if course else la.external_course_id,
            "provider": course.provider.value if course else "iGOT",
            "status": la.status.value,
            "progress": la.progress,
            "started_at": la.started_at.isoformat() if la.started_at else None,
            "completed_at": la.completed_at.isoformat() if la.completed_at else None
        })
    return {"activities": result, "total": len(result)}
