"""
Competency Engine — Evidence-weighted competency scoring.
"""
import logging
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from backend.models import UserCompetency, Competency, Assessment, LearningActivity, LearningStatus

logger = logging.getLogger("competency_engine")

# Evidence weights (must sum to ~1.0 in relative importance)
WEIGHTS = {
    "baseline": 0.35,
    "post_course": 0.35,
    "pdf_quiz": 0.20,
    "adaptive": 0.10,
}


def update_competency_from_assessment(
    db: Session, user_id: int, competency_name: str,
    assessment_score: float, assessment_type: str = "post_course"
) -> dict:
    """Update a user's competency level based on new assessment evidence."""
    competency = db.query(Competency).filter(Competency.name == competency_name).first()
    if not competency:
        logger.warning(f"Competency '{competency_name}' not found.")
        return {}

    user_comp = db.query(UserCompetency).filter(
        UserCompetency.user_id == user_id,
        UserCompetency.competency_id == competency.id
    ).first()

    if not user_comp:
        user_comp = UserCompetency(
            user_id=user_id, competency_id=competency.id,
            current_level=0.0, confidence_score=0.3, evidence_count=0
        )
        db.add(user_comp)

    old_level = user_comp.current_level
    weight = WEIGHTS.get(assessment_type, 0.20)
    evidence_count = user_comp.evidence_count + 1

    # Weighted update: existing level gets more weight as evidence accumulates
    existing_weight = min(0.80, 0.50 + (evidence_count - 1) * 0.05)
    new_weight = 1.0 - existing_weight
    new_weight = max(new_weight, weight)

    updated_level = (old_level * existing_weight) + (assessment_score * new_weight)
    updated_level = min(100.0, max(0.0, updated_level))

    confidence = min(1.0, 0.3 + evidence_count * 0.1)

    user_comp.current_level = round(updated_level, 1)
    user_comp.confidence_score = round(confidence, 2)
    user_comp.evidence_count = evidence_count
    user_comp.last_assessed_at = datetime.utcnow()
    db.commit()

    logger.info(f"User {user_id} | {competency_name}: {old_level:.1f} → {updated_level:.1f}")
    return {
        "competency": competency_name,
        "old_level": round(old_level, 1),
        "new_level": round(updated_level, 1),
        "change": round(updated_level - old_level, 1),
        "evidence_count": evidence_count
    }


def set_baseline_competencies(db: Session, user_id: int, scores: dict) -> list:
    """Set initial competency levels from baseline assessment."""
    results = []
    for competency_name, score in scores.items():
        r = update_competency_from_assessment(db, user_id, competency_name, score, "baseline")
        if r:
            results.append(r)
    return results


def get_skill_readiness_score(user_competencies: list, role_requirements: list) -> float:
    """
    Overall readiness = weighted average of (current/required) for each competency.
    Priority 3 competencies weighted 3x, priority 2 weighted 2x, priority 1 weighted 1x.
    """
    if not role_requirements:
        return 0.0

    req_map = {r.competency_id: r for r in role_requirements}
    total_weight = 0.0
    weighted_sum = 0.0

    for uc in user_competencies:
        if uc.competency_id in req_map:
            req = req_map[uc.competency_id]
            priority_weight = req.priority
            ratio = min(1.0, uc.current_level / max(1, req.required_level))
            weighted_sum += ratio * priority_weight
            total_weight += priority_weight

    return round((weighted_sum / total_weight * 100) if total_weight > 0 else 0.0, 1)
