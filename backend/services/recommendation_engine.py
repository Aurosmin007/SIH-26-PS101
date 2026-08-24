"""
Recommendation Engine — Multi-factor weighted course ranking.
"""
import math
import logging
from typing import List, Dict
from backend.config import settings

logger = logging.getLogger("recommendation_engine")


def _tag_overlap(gap_competency: str, course_tags: list) -> float:
    """Simple keyword-based semantic similarity score (0-1)."""
    gap_words = set(gap_competency.lower().split())
    tag_words = set(" ".join(course_tags).lower().split())
    if not gap_words or not tag_words:
        return 0.0
    overlap = len(gap_words & tag_words)
    return min(1.0, overlap / len(gap_words))


def _difficulty_fit_score(gap_value: float, course_difficulty: str) -> float:
    """Match course difficulty to gap size."""
    mapping = {
        "Beginner": (0, 30),
        "Intermediate": (20, 50),
        "Advanced": (35, 100)
    }
    low, high = mapping.get(course_difficulty, (0, 100))
    if low <= gap_value <= high:
        return 1.0
    distance = min(abs(gap_value - low), abs(gap_value - high))
    return max(0.0, 1.0 - distance / 50.0)


def _competency_gap_match(gap_competency: str, course_competency_tags: list) -> float:
    """How well does the course address the competency gap? (0-1)"""
    if not course_competency_tags:
        return 0.0
    course_comps_lower = [c.lower() for c in course_competency_tags]
    gap_lower = gap_competency.lower()
    if gap_lower in course_comps_lower:
        return 1.0
    # Partial match
    for c in course_comps_lower:
        if gap_lower in c or c in gap_lower:
            return 0.7
    return _tag_overlap(gap_competency, course_competency_tags) * 0.5


def _career_relevance(career_aspiration: str, course_tags: list) -> float:
    """Score based on career goal alignment."""
    career_keywords = {
        "Technical Specialist": ["python", "sql", "data", "programming", "engineering"],
        "Statistical Expert": ["sampling", "survey", "statistics", "inference", "econometrics"],
        "Managerial Leadership": ["leadership", "management", "stakeholder", "strategic", "team"],
        "Data/AI Specialist": ["AI", "ML", "machine-learning", "big-data", "analytics"],
        "Policy & Analytics": ["policy", "sdg", "analytics", "visualization", "governance"],
    }
    if not career_aspiration or career_aspiration not in career_keywords:
        return 0.5
    relevant = career_keywords[career_aspiration]
    tag_str = " ".join(course_tags).lower()
    matches = sum(1 for kw in relevant if kw.lower() in tag_str)
    return min(1.0, matches / len(relevant))


def score_course_for_gap(
    course: dict,
    gap: dict,
    completed_course_ids: list,
    career_aspiration: str = "",
    department: str = ""
) -> float:
    """
    Compute recommendation score for a course against a skill gap.
    Score = 0.35*gap_match + 0.20*role_relevance + 0.15*semantic + 0.10*career + 0.10*dept + 0.05*difficulty + 0.05*history
    """
    if course.get("id") in completed_course_ids:
        return 0.0  # Never re-recommend completed courses

    gap_competency = gap["competency_name"]
    course_tags = course.get("competency_tags", []) + course.get("tags", [])

    gap_match = _competency_gap_match(gap_competency, course.get("competency_tags", []))
    role_relevance = _tag_overlap(gap_competency, course_tags)
    semantic = _tag_overlap(gap_competency, course_tags)
    career = _career_relevance(career_aspiration, course_tags)
    dept_score = 0.6  # neutral; can be enhanced with dept priority data
    difficulty = _difficulty_fit_score(gap["gap"], course.get("difficulty", "Intermediate"))
    history_score = 0.5  # neutral baseline

    score = (
        settings.REC_WEIGHT_GAP * gap_match +
        settings.REC_WEIGHT_ROLE * role_relevance +
        settings.REC_WEIGHT_SEMANTIC * semantic +
        settings.REC_WEIGHT_CAREER * career +
        settings.REC_WEIGHT_DEPT * dept_score +
        settings.REC_WEIGHT_DIFFICULTY * difficulty +
        settings.REC_WEIGHT_HISTORY * history_score
    )
    return round(score, 4)


def generate_recommendations(
    gaps: List[Dict],
    all_courses: List[Dict],
    completed_course_ids: List[str],
    career_aspiration: str = "",
    department: str = "",
    top_n: int = 8
) -> List[Dict]:
    """
    Rank all courses against top gaps and return top N recommendations with explanations.
    """
    if not gaps or not all_courses:
        return []

    scored = []
    top_gaps = [g for g in gaps if g["gap"] > 5][:5]

    for course in all_courses:
        best_score = 0.0
        best_gap = None
        for gap in top_gaps:
            s = score_course_for_gap(course, gap, completed_course_ids, career_aspiration, department)
            if s > best_score:
                best_score = s
                best_gap = gap

        if best_score > 0.1 and best_gap:
            scored.append({
                "course": course,
                "score": best_score,
                "primary_gap": best_gap,
                "why": _generate_explanation(course, best_gap, best_score)
            })

    scored.sort(key=lambda x: -x["score"])
    return scored[:top_n]


def _generate_explanation(course: dict, gap: dict, score: float) -> str:
    comp = gap["competency_name"]
    current = gap["current_level"]
    required = gap["required_level"]
    gap_val = gap["gap"]
    title = course.get("title", "This course")
    return (
        f"Recommended because your {comp} competency is {current:.0f}%, "
        f"while your role requires {required}%. "
        f"This course directly addresses the {gap_val:.0f}-point gap in {comp}."
    )


def generate_learning_path(recommendations: List[Dict]) -> List[Dict]:
    """Order recommendations into a logical sequential learning path."""
    difficulty_order = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}
    path = sorted(
        recommendations,
        key=lambda r: difficulty_order.get(r["course"].get("difficulty", "Intermediate"), 2)
    )
    return [{
        "step": i + 1,
        "course_id": r["course"]["id"],
        "course_title": r["course"]["title"],
        "provider": r["course"].get("provider", ""),
        "difficulty": r["course"].get("difficulty", ""),
        "duration": r["course"].get("duration", ""),
        "competency_tags": r["course"].get("competency_tags", []),
        "reason": r["why"],
        "gap_addressed": r["primary_gap"]["competency_name"],
        "expected_gain": min(30, r["primary_gap"]["gap"] * 0.6)
    } for i, r in enumerate(path)]
