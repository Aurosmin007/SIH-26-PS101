"""Domain-aware baseline assessment generator router."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, Competency, UserCompetency
from backend.dependencies import get_current_user
from backend.domains import MOSPI_DOMAINS
from backend.services.competency_engine import update_competency_from_assessment

router = APIRouter(prefix="/api/baseline", tags=["baseline"])


@router.get("/questions")
def get_baseline_questions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate 15 domain-aware diagnostic questions based on User Role + Domain + Current Assignment."""
    domain_name = current_user.domain_of_work or "Labour Statistics"
    assignment = current_user.current_assignment or "Survey Operations"

    # Core statistical & technical questions
    base_questions = [
        {
            "id": 1,
            "competency": "Sampling Methods",
            "question": f"In conducting the {assignment} under {domain_name}, which sampling technique reduces variance for heterogeneous sub-populations?",
            "options": {"A": "Simple Random Sampling", "B": "Stratified Cluster Sampling", "C": "Convenience Sampling", "D": "Systematic Sampling"},
            "correct": "B"
        },
        {
            "id": 2,
            "competency": "Survey Design",
            "question": "What is the primary method to prevent Non-Sampling Errors during field data collection?",
            "options": {"A": "Increasing sample size", "B": "Standardized enumerator training and CAPI validation rules", "C": "Post-stratification weighting", "D": "Replacing non-respondents arbitrarily"},
            "correct": "B"
        },
        {
            "id": 3,
            "competency": "Data Cleaning",
            "question": "When detecting multivariate outliers in large-scale survey microdata, which distance measure is most appropriate?",
            "options": {"A": "Euclidean Distance", "B": "Mahalanobis Distance", "C": "Manhattan Distance", "D": "Cosine Similarity"},
            "correct": "B"
        },
        {
            "id": 4,
            "competency": "Python",
            "question": "Which pandas operation efficiently aggregates large survey datasets without memory overhead?",
            "options": {"A": "df.apply()", "B": "df.groupby().agg()", "C": "For-loop over df.iterrows()", "D": "df.to_dict()"},
            "correct": "B"
        },
        {
            "id": 5,
            "competency": "SQL",
            "question": "Which SQL clause is used to filter aggregated group results after a GROUP BY statement?",
            "options": {"A": "WHERE", "B": "HAVING", "C": "QUALIFY", "D": "ORDER BY"},
            "correct": "B"
        },
        {
            "id": 6,
            "competency": "Data Visualization",
            "question": "Which visualization chart type is recommended for displaying official statistical time-series trend with confidence intervals?",
            "options": {"A": "Pie Chart", "B": "Line Chart with shaded error bands", "C": "Donut Chart", "D": "Scatterplot without trendline"},
            "correct": "B"
        },
        {
            "id": 7,
            "competency": "AI & Machine Learning",
            "question": "In automated survey response coding using NLP, what is the primary role of TF-IDF vectors?",
            "options": {"A": "Extract image features", "B": "Measure term frequency weighted by inverse document frequency", "C": "Generate synthetic survey records", "D": "Perform clustering"},
            "correct": "B"
        },
        {
            "id": 8,
            "competency": "GIS",
            "question": "Which spatial vector format is standard for mapping enumeration blocks in MoSPI field surveys?",
            "options": {"A": "GeoJSON / ESRI Shapefile", "B": "CSV", "C": "MP4", "D": "TXT"},
            "correct": "A"
        },
        {
            "id": 9,
            "competency": "Data Quality",
            "question": "What is the primary indicator of data quality in official statistics frameworks?",
            "options": {"A": "Relevance, Accuracy, Timeliness, Accessibility, and Coherence", "B": "Dataset file size", "C": "Number of columns", "D": "Execution speed"},
            "correct": "A"
        },
        {
            "id": 10,
            "competency": "Time Series Analysis",
            "question": "Which component is removed when performing seasonal adjustment on quarterly macroeconomic indicators?",
            "options": {"A": "Secular Trend", "B": "Seasonal Variations", "C": "Irregular Noise", "D": "Cyclical Fluctuation"},
            "correct": "B"
        },
        {
            "id": 11,
            "competency": "Demographic Analysis",
            "question": "Which demographic measure represents the ratio of dependents to the working-age population?",
            "options": {"A": "Dependency Ratio", "B": "Sex Ratio", "C": "Fertility Rate", "D": "Mortality Rate"},
            "correct": "A"
        },
        {
            "id": 12,
            "competency": "Cybersecurity",
            "question": "What security principle ensures microdata anonymization before public archiving?",
            "options": {"A": "k-Anonymity & Differential Privacy", "B": "Symmetric Encryption", "C": "Compression", "D": "Port Blocking"},
            "correct": "A"
        },
        {
            "id": 13,
            "competency": "Communication",
            "question": "How should complex statistical findings be communicated to executive policymakers?",
            "options": {"A": "Raw mathematical equations only", "B": "Clear executive summaries with actionable key insights & visual charts", "C": "Unformatted CSV tables", "D": "Verbose academic dissertations"},
            "correct": "B"
        },
        {
            "id": 14,
            "competency": "Project Management",
            "question": "Which framework ensures timely completion of multi-phase national survey operations?",
            "options": {"A": "Gantt Chart & Critical Path Method (CPM)", "B": "Random assignment", "C": "Waterfall only", "D": "Ad-hoc scheduling"},
            "correct": "A"
        },
        {
            "id": 15,
            "competency": "Data Ethics",
            "question": "Under Official Statistics Guidelines, individual respondent survey privacy is protected by:",
            "options": {"A": "Collection of Statistics Act", "B": "Public disclosure", "C": "Commercial licensing", "D": "Social media posting"},
            "correct": "A"
        }
    ]

    return {
        "domain": domain_name,
        "assignment": assignment,
        "questions": base_questions
    }


@router.post("/submit")
def submit_baseline(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Process baseline submission, calculate scores based on answers & domain, store evidence in DB."""
    answers = data.get("answers", {})  # { "1": "B", "2": "A", ... }
    
    # Competency map for questions
    comp_map = {
        "1": ("Sampling Methods", "B"),
        "2": ("Survey Design", "B"),
        "3": ("Data Cleaning", "B"),
        "4": ("Python", "B"),
        "5": ("SQL", "B"),
        "6": ("Data Visualization", "B"),
        "7": ("AI & Machine Learning", "B"),
        "8": ("GIS", "A"),
        "9": ("Data Quality", "A"),
        "10": ("Time Series Analysis", "B"),
        "11": ("Demographic Analysis", "A"),
        "12": ("Cybersecurity", "A"),
        "13": ("Communication", "B"),
        "14": ("Project Management", "A"),
        "15": ("Data Ethics", "A"),
    }

    # Domain specific bonuses
    domain_bonus = {
        "Labour Statistics": ["Sampling Methods", "Survey Design", "Data Quality", "Data Cleaning"],
        "Agricultural Statistics": ["GIS", "Sampling Methods", "Data Quality", "Python"],
        "Industrial Statistics": ["Time Series Analysis", "SQL", "Data Visualization"],
        "Price Statistics": ["Time Series Analysis", "Data Quality", "SQL"],
        "National Accounts": ["Time Series Analysis", "SQL", "Data Quality"],
        "Data Analytics": ["Python", "SQL", "Data Visualization", "AI & Machine Learning"],
        "GIS / Spatial Statistics": ["GIS", "Python", "Data Visualization"],
        "AI / Data Science": ["AI & Machine Learning", "Python", "SQL", "Cybersecurity"],
    }

    user_domain = current_user.domain_of_work or "Labour Statistics"
    bonus_comps = domain_bonus.get(user_domain, ["Sampling Methods", "Survey Design"])

    all_comps = db.query(Competency).all()

    for q_id, (comp_name, correct_ans) in comp_map.items():
        user_ans = answers.get(q_id) or answers.get(int(q_id))
        is_correct = (user_ans == correct_ans)
        
        base_score = 75.0 if is_correct else 35.0
        if comp_name in bonus_comps:
            base_score += 10.0
            
        comp = db.query(Competency).filter(Competency.name == comp_name).first()
        if comp:
            update_competency_from_assessment(db, current_user.id, comp.name, base_score, assessment_type="baseline")

    # Update any remaining competencies to plausible baseline levels
    for comp in all_comps:
        uc = db.query(UserCompetency).filter(UserCompetency.user_id == current_user.id, UserCompetency.competency_id == comp.id).first()
        if not uc:
            score = 65.0 if comp.name in bonus_comps else 40.0
            update_competency_from_assessment(db, current_user.id, comp.name, score, assessment_type="baseline")

    current_user.baseline_completed = True
    db.commit()

    return {"success": True, "message": "Baseline assessment score calculated and stored."}
