"""
Gap Analysis Engine — Computes and classifies skill gaps.
"""
from typing import List, Dict
from backend.config import settings


def classify_gap(gap: float) -> str:
    """Classify gap into COMPETENT / MODERATE / HIGH / CRITICAL."""
    if gap <= settings.GAP_COMPETENT_MAX:
        return "COMPETENT"
    elif gap <= settings.GAP_MODERATE_MAX:
        return "MODERATE"
    elif gap <= settings.GAP_HIGH_MAX:
        return "HIGH"
    else:
        return "CRITICAL"


def compute_gaps(user_competencies: list, role_requirements: list) -> List[Dict]:
    """
    Returns sorted list of skill gap objects.
    gap = required_level - current_level
    """
    uc_map = {uc.competency_id: uc for uc in user_competencies}
    gaps = []

    for req in role_requirements:
        current = 0.0
        if req.competency_id in uc_map:
            current = uc_map[req.competency_id].current_level

        gap_value = max(0.0, req.required_level - current)
        gaps.append({
            "competency_id": req.competency_id,
            "competency_name": req.competency.name if req.competency else "Unknown",
            "domain": req.competency.domain.name if req.competency and req.competency.domain else "Unknown",
            "current_level": round(current, 1),
            "required_level": req.required_level,
            "gap": round(gap_value, 1),
            "gap_classification": classify_gap(gap_value),
            "priority": req.priority
        })

    # Sort by priority (desc) then gap (desc)
    gaps.sort(key=lambda x: (-x["priority"], -x["gap"]))
    return gaps


def get_top_gaps(gaps: List[Dict], n: int = 5) -> List[Dict]:
    """Return top N gaps (critical/high priority)."""
    critical = [g for g in gaps if g["gap_classification"] in ("CRITICAL", "HIGH")]
    return (critical + [g for g in gaps if g not in critical])[:n]
