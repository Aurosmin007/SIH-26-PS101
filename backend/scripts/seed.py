"""
Database seed script — loads competency framework, roles, courses, and creates demo users.
Run with: python -m backend.scripts.seed
"""
import json
import os
import sys
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from passlib.context import CryptContext
from hashlib import sha256
from backend.database import SessionLocal, engine, Base
from backend.models import (
    User, UserRole, Organization, JobRole, CompetencyDomain,
    Competency, RoleCompetencyRequirement, UserCompetency, Course,
    LearningActivity, LearningStatus, CourseProvider, Assessment, AssessmentType, Question
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed")

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def seed_database():
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Organizations
        logger.info("Seeding organizations...")
        orgs_data = [
            ("National Statistical Office", "NSO"),
            ("Field Operations Division", "FOD"),
            ("National Data Archive", "NAD"),
            ("Central Statistical Office", "CSO"),
            ("NSSTA", "NSSTA"),
            ("Ministry of Statistics & PI", "MoSPI"),
            ("State Directorate of Economics & Statistics", "DES"),
        ]
        orgs = {}
        for name, code in orgs_data:
            existing = db.query(Organization).filter(Organization.name == name).first()
            if not existing:
                org = Organization(name=name, department=code)
                db.add(org)
                db.flush()
                orgs[code] = org
            else:
                orgs[code] = existing
        db.commit()

        # 2. Competency Framework
        logger.info("Seeding competency framework...")
        with open(os.path.join(DATA_DIR, "competency_framework.json")) as f:
            framework = json.load(f)

        comp_domain_map = {}
        comp_map = {}
        for domain_data in framework["domains"]:
            existing_domain = db.query(CompetencyDomain).filter(CompetencyDomain.name == domain_data["name"]).first()
            if not existing_domain:
                domain = CompetencyDomain(
                    name=domain_data["name"],
                    description=domain_data["description"],
                    color=domain_data.get("color", "#3B82F6")
                )
                db.add(domain)
                db.flush()
            else:
                domain = existing_domain
            comp_domain_map[domain_data["name"]] = domain

            for comp_data in domain_data["competencies"]:
                existing_comp = db.query(Competency).filter(Competency.name == comp_data["name"]).first()
                if not existing_comp:
                    comp = Competency(
                        name=comp_data["name"],
                        domain_id=domain.id,
                        description=comp_data["description"],
                        tags=comp_data.get("tags", []),
                        is_emerging=comp_data.get("is_emerging", False)
                    )
                    db.add(comp)
                    db.flush()
                    comp_map[comp_data["name"]] = comp
                else:
                    comp_map[comp_data["name"]] = existing_comp
        db.commit()

        # 3. Job Roles
        logger.info("Seeding job roles...")
        with open(os.path.join(DATA_DIR, "roles.json")) as f:
            roles_data = json.load(f)

        role_map = {}
        for role_data in roles_data["roles"]:
            existing_role = db.query(JobRole).filter(JobRole.name == role_data["name"]).first()
            if not existing_role:
                role = JobRole(
                    name=role_data["name"],
                    description=role_data["description"],
                    department=role_data["department"],
                    level=role_data["level"]
                )
                db.add(role)
                db.flush()
                role_map[role_data["name"]] = role

                # Add competency requirements
                for comp_name, req in role_data["competency_requirements"].items():
                    if comp_name in comp_map:
                        rcr = RoleCompetencyRequirement(
                            role_id=role.id,
                            competency_id=comp_map[comp_name].id,
                            required_level=req["required"],
                            priority=req["priority"]
                        )
                        db.add(rcr)
            else:
                role_map[role_data["name"]] = existing_role
        db.commit()

        # 4. iGOT Courses
        logger.info("Seeding iGOT course catalog...")
        with open(os.path.join(DATA_DIR, "demo_igot_catalog.json")) as f:
            igot_courses = json.load(f)

        course_map = {}
        for c in igot_courses:
            existing = db.query(Course).filter(Course.external_course_id == c["id"]).first()
            if not existing:
                course = Course(
                    external_course_id=c["id"],
                    provider=CourseProvider.IGOT,
                    title=c["title"],
                    description=c.get("description", ""),
                    learning_outcomes=c.get("learning_outcomes", []),
                    competency_tags=c.get("competency_tags", []),
                    tags=c.get("tags", []),
                    difficulty=c.get("difficulty", "Intermediate"),
                    duration=c.get("duration", ""),
                    language=c.get("language", "English"),
                    course_url=c.get("course_url", "https://igotkarmayogi.gov.in/"),
                    launch_url=c.get("launch_url", "https://igotkarmayogi.gov.in/"),
                    mode=c.get("mode", "Online / Self-Paced"),
                    source="demo"
                )
                db.add(course)
                db.flush()
                course_map[c["id"]] = course
            else:
                course_map[c["id"]] = existing
        db.commit()

        # 5. Demo Users
        logger.info("Seeding demo users...")
        demo_users = [
            # Primary demo persona
            {
                "name": "Anita Sharma", "email": "anita@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Senior Statistical Officer", "department": "National Statistical Office",
                "division": "Data Analytics", "job_role_name": "Senior Statistical Officer",
                "years_experience": 5, "education": "M.Sc. Statistics",
                "career_aspiration": "Data/AI Specialist", "org_code": "NSO",
                "competencies": {
                    "Sampling Methods": 82, "Survey Design": 71, "Data Quality": 74,
                    "Statistical Inference": 65, "Official Statistics Methodology": 76,
                    "Python": 38, "AI & Machine Learning": 29, "SQL": 61,
                    "R Programming": 45, "Data Visualization": 63, "GIS": 46,
                    "Communication": 76, "Leadership": 68, "Ethics & Integrity": 80,
                    "National Accounts": 55, "Time Series Analysis": 48, "Project Management": 58
                }
            },
            # Admin user
            {
                "name": "Rajesh Kumar", "email": "admin@statskill.demo",
                "password": "admin123", "role": UserRole.ADMIN,
                "designation": "Deputy Director", "department": "National Statistical Office",
                "division": "Administration", "job_role_name": "Deputy Director",
                "years_experience": 15, "education": "Ph.D. Statistics",
                "career_aspiration": "Managerial Leadership", "org_code": "NSO",
                "competencies": {}
            },
            # Additional employees
            {
                "name": "Priya Nair", "email": "priya@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Statistical Officer", "department": "Field Operations Division",
                "division": "South Zone", "job_role_name": "Survey Officer",
                "years_experience": 3, "education": "B.Sc. Statistics",
                "career_aspiration": "Statistical Expert", "org_code": "FOD",
                "competencies": {"Survey Design": 68, "Sampling Methods": 72, "Data Quality": 65, "Communication": 70, "GIS": 38, "Python": 25}
            },
            {
                "name": "Arjun Mehta", "email": "arjun@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Data Analyst", "department": "National Statistical Office",
                "division": "Data Analytics", "job_role_name": "Data Analyst",
                "years_experience": 4, "education": "M.Tech Data Science",
                "career_aspiration": "Data/AI Specialist", "org_code": "NSO",
                "competencies": {"Python": 72, "SQL": 68, "Data Visualization": 75, "AI & Machine Learning": 58, "R Programming": 42, "Statistical Inference": 60}
            },
            {
                "name": "Sunita Verma", "email": "sunita@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Senior Statistical Officer", "department": "Central Statistical Office",
                "division": "Agricultural Statistics", "job_role_name": "Senior Statistical Officer",
                "years_experience": 8, "education": "M.A. Economics",
                "career_aspiration": "Statistical Expert", "org_code": "CSO",
                "competencies": {"Agricultural Statistics": 82, "Sampling Methods": 76, "Survey Design": 78, "National Accounts": 65, "Python": 32, "AI & Machine Learning": 22, "Data Visualization": 55}
            },
            {
                "name": "Mohammed Khan", "email": "mohammed@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Statistical Programmer", "department": "National Statistical Office",
                "division": "IT Division", "job_role_name": "Statistical Programmer",
                "years_experience": 6, "education": "B.Tech Computer Science",
                "career_aspiration": "Technical Specialist", "org_code": "NSO",
                "competencies": {"Python": 82, "SQL": 78, "R Programming": 65, "Data Engineering": 72, "AI & Machine Learning": 68, "APIs & Web Services": 70, "Cybersecurity": 55}
            },
            {
                "name": "Kavya Reddy", "email": "kavya@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Assistant Director", "department": "National Data Archive",
                "division": "Data Management", "job_role_name": "Assistant Director",
                "years_experience": 10, "education": "M.Sc. Statistics",
                "career_aspiration": "Managerial Leadership", "org_code": "NAD",
                "competencies": {"Data Quality": 78, "Metadata Standards": 72, "Open Data": 65, "Data Governance": 60, "Leadership": 72, "Project Management": 70, "Communication": 78}
            },
            {
                "name": "Deepak Joshi", "email": "deepak@statskill.demo",
                "password": "demo123", "role": UserRole.EMPLOYEE,
                "designation": "Junior Statistical Officer", "department": "Field Operations Division",
                "division": "North Zone", "job_role_name": "Junior Statistical Officer",
                "years_experience": 1, "education": "B.Sc. Statistics",
                "career_aspiration": "Statistical Expert", "org_code": "FOD",
                "competencies": {"Survey Design": 48, "Sampling Methods": 52, "Data Quality": 55, "Excel & Spreadsheets": 68, "Communication": 58}
            },
        ]

        for ud in demo_users:
            existing = db.query(User).filter(User.email == ud["email"]).first()
            if existing:
                continue

            org = orgs.get(ud["org_code"])
            role = role_map.get(ud["job_role_name"])

            user = User(
                name=ud["name"], email=ud["email"],
                hashed_password=hash_password(ud["password"]),
                role=ud["role"],
                designation=ud["designation"], department=ud["department"],
                division=ud["division"], job_role_id=role.id if role else None,
                years_experience=ud["years_experience"], education=ud["education"],
                career_aspiration=ud["career_aspiration"],
                organization_id=org.id if org else None,
                onboarding_completed=True, baseline_completed=True
            )
            db.add(user)
            db.flush()

            # Add competencies
            for comp_name, level in ud.get("competencies", {}).items():
                if comp_name in comp_map:
                    uc = UserCompetency(
                        user_id=user.id, competency_id=comp_map[comp_name].id,
                        current_level=float(level), confidence_score=0.8, evidence_count=3
                    )
                    db.add(uc)

            # Add some learning activities for demo richness
            if ud.get("competencies"):
                for cid in ["igot-001", "igot-002"][:1]:
                    if cid in course_map:
                        la = LearningActivity(
                            user_id=user.id, course_id=course_map[cid].id,
                            external_course_id=cid, status=LearningStatus.COMPLETED, progress=100.0
                        )
                        db.add(la)

        db.commit()
        logger.info("✅ Database seeded successfully!")
        logger.info("\n📋 Demo Credentials:")
        logger.info("  👤 Anita Sharma (Employee): anita@statskill.demo / demo123")
        logger.info("  👤 Rajesh Kumar (Admin):    admin@statskill.demo / admin123")
        logger.info("  👤 Arjun Mehta  (Analyst):  arjun@statskill.demo / demo123")

    except Exception as e:
        db.rollback()
        logger.error(f"Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
