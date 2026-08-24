"""AI Learner Assistant — StatSkill Copilot."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, UserCompetency, Competency, LearningActivity, Assessment
from backend.dependencies import get_current_user
from backend.services.llm_service import get_llm_service
from backend.services.gap_analysis import compute_gaps
from backend.models import RoleCompetencyRequirement

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class AssistantRequest(BaseModel):
    message: str


COPILOT_SYSTEM = """You are StatSkill Copilot, the AI learning assistant for StatSkill AI — India's Official Statistical System's skill intelligence platform.
You help government statistical officials understand their competency profiles, skill gaps and learning recommendations.
Be professional, concise and government-appropriate. Always base your responses on the user's actual data provided.
You must NOT reveal other employees' private data. Only answer based on the context provided.
If asked about topics outside skill development, politely redirect to learning topics."""


@router.post("/chat")
def chat_with_copilot(
    req: AssistantRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Build user context
    user_comps = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id).all()
    competency_summary = []
    for uc in user_comps[:10]:  # Limit context size
        comp = uc.competency
        competency_summary.append(f"- {comp.name if comp else 'Unknown'}: {uc.current_level:.0f}%")

    gaps_context = ""
    if current_user.job_role_id:
        role_reqs = db.query(RoleCompetencyRequirement).filter(
            RoleCompetencyRequirement.role_id == current_user.job_role_id
        ).all()
        gaps = compute_gaps(user_comps, role_reqs)
        top_gaps = gaps[:5]
        gaps_context = "\n".join([
            f"- {g['competency_name']}: Gap of {g['gap']:.0f} points ({g['gap_classification']})"
            for g in top_gaps
        ])

    recent_learning = db.query(LearningActivity).filter(
        LearningActivity.user_id == current_user.id
    ).order_by(LearningActivity.created_at.desc()).limit(3).all()
    learning_context = "\n".join([
        f"- {la.external_course_id}: {la.status.value}"
        for la in recent_learning
    ])

    user_context = f"""
USER PROFILE:
Name: {current_user.name}
Designation: {current_user.designation or 'Not set'}
Department: {current_user.department or 'Not set'}
Career Aspiration: {current_user.career_aspiration or 'Not set'}
Experience: {current_user.years_experience or 0} years

CURRENT COMPETENCIES:
{chr(10).join(competency_summary) if competency_summary else 'No competency data yet.'}

TOP SKILL GAPS:
{gaps_context if gaps_context else 'No gap data yet.'}

RECENT LEARNING:
{learning_context if learning_context else 'No recent learning activity.'}
"""

    llm = get_llm_service()

    if llm.is_llm_available:
        response = llm.generate_text(
            system_prompt=COPILOT_SYSTEM + "\n\n" + user_context,
            user_prompt=req.message,
            max_tokens=600
        )
        if response:
            return {"response": response, "powered_by": "AI"}

    # Fallback: rule-based responses
    response = _rule_based_response(req.message, current_user, user_comps, gaps_context)
    return {"response": response, "powered_by": "rule-based"}


def _rule_based_response(message: str, user: User, comps: list, gaps: str) -> str:
    msg = message.lower()

    if "next" in msg or "learn" in msg or "recommend" in msg:
        if gaps:
            return f"Based on your competency profile, I recommend focusing on your top skill gaps:\n\n{gaps}\n\nVisit the **Learning Path** tab to see your personalized AI-recommended courses."
        return "Please complete your baseline assessment to get personalized recommendations."

    elif "gap" in msg:
        if gaps:
            return f"Your current top skill gaps are:\n\n{gaps}\n\nThese are areas where your current competency is below your role requirement."
        return "No gap data found. Please complete your onboarding and baseline assessment."

    elif "competenc" in msg or "skill" in msg:
        if comps:
            top = sorted(comps, key=lambda x: -x.current_level)[:3]
            strong = [f"{c.competency.name}: {c.current_level:.0f}%" for c in top if c.competency]
            return f"Your strongest competencies are:\n" + "\n".join(f"• {s}" for s in strong) + "\n\nFor a full view, check the **Competencies** tab."
        return "No competency data yet. Complete your baseline assessment to get your profile."

    elif "python" in msg or "ai" in msg or "ml" in msg:
        return ("I recommend the **Python for Data Analysis** course on iGOT Karmayogi "
                "as a first step, followed by **Machine Learning Fundamentals**. "
                "These directly address the most common technical skill gaps for statisticians.")

    elif "hello" in msg or "hi" in msg or "help" in msg:
        return (f"Hello {user.name}! 👋 I'm **StatSkill Copilot**, your AI learning assistant.\n\n"
                "I can help you with:\n"
                "• Understanding your skill gaps\n"
                "• Finding the right learning interventions\n"
                "• Explaining competency requirements\n"
                "• Tracking your learning progress\n\n"
                "What would you like to know?")

    return ("I'm here to help with your learning journey. Try asking me:\n"
            "• *What are my biggest skill gaps?*\n"
            "• *What should I learn next?*\n"
            "• *What courses will improve my Python skills?*")
