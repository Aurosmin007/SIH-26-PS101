"""
StatSkill AI — All SQLAlchemy models in a single file.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    Text, ForeignKey, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum
from backend.database import Base


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    EMPLOYEE = "EMPLOYEE"
    TRAINER = "TRAINER"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class GapClassification(str, enum.Enum):
    COMPETENT = "COMPETENT"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class CourseProvider(str, enum.Enum):
    IGOT = "IGOT"
    NSSTA = "NSSTA"
    TPAC = "TPAC"
    OTHER = "OTHER"


class LearningStatus(str, enum.Enum):
    ENROLLED = "ENROLLED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DROPPED = "DROPPED"


class AssessmentType(str, enum.Enum):
    BASELINE = "BASELINE"
    POST_COURSE = "POST_COURSE"
    PDF_QUIZ = "PDF_QUIZ"
    ADAPTIVE = "ADAPTIVE"


# ---------------------------------------------------------------------------
# User & Organization
# ---------------------------------------------------------------------------

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    department = Column(String(200))
    parent_org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="organization")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    hashed_password = Column(String(300), nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.EMPLOYEE)

    # Professional profile
    designation = Column(String(200))
    department = Column(String(200))
    division = Column(String(200))
    job_role_id = Column(Integer, ForeignKey("job_roles.id"), nullable=True)
    years_experience = Column(Integer, default=0)
    education = Column(String(300))
    current_assignment = Column(String(300))
    domain_of_work = Column(String(200))
    preferred_language = Column(String(20), default="en")
    career_aspiration = Column(String(100))
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)

    # Flags
    is_active = Column(Boolean, default=True)
    onboarding_completed = Column(Boolean, default=False)
    baseline_completed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    organization = relationship("Organization", back_populates="users")
    job_role = relationship("JobRole", back_populates="users")
    user_competencies = relationship("UserCompetency", back_populates="user", cascade="all, delete-orphan")
    learning_activities = relationship("LearningActivity", back_populates="user", cascade="all, delete-orphan")
    assessments = relationship("Assessment", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Role & Competency Framework
# ---------------------------------------------------------------------------

class JobRole(Base):
    __tablename__ = "job_roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    description = Column(Text)
    department = Column(String(200))
    level = Column(Integer, default=1)  # 1=Junior, 5=Senior

    users = relationship("User", back_populates="job_role")
    competency_requirements = relationship("RoleCompetencyRequirement", back_populates="role", cascade="all, delete-orphan")


class CompetencyDomain(Base):
    __tablename__ = "competency_domains"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    color = Column(String(20), default="#3B82F6")

    competencies = relationship("Competency", back_populates="domain")


class Competency(Base):
    __tablename__ = "competencies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    domain_id = Column(Integer, ForeignKey("competency_domains.id"), nullable=False)
    description = Column(Text)
    tags = Column(JSON, default=list)
    is_emerging = Column(Boolean, default=False)

    domain = relationship("CompetencyDomain", back_populates="competencies")
    role_requirements = relationship("RoleCompetencyRequirement", back_populates="competency")
    user_competencies = relationship("UserCompetency", back_populates="competency")


class RoleCompetencyRequirement(Base):
    __tablename__ = "role_competency_requirements"

    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("job_roles.id"), nullable=False)
    competency_id = Column(Integer, ForeignKey("competencies.id"), nullable=False)
    required_level = Column(Integer, nullable=False)  # 0-100
    priority = Column(Integer, default=1)  # 1=Normal, 2=High, 3=Critical

    role = relationship("JobRole", back_populates="competency_requirements")
    competency = relationship("Competency", back_populates="role_requirements")


class UserCompetency(Base):
    __tablename__ = "user_competencies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    competency_id = Column(Integer, ForeignKey("competencies.id"), nullable=False)
    current_level = Column(Float, default=0.0)  # 0-100
    confidence_score = Column(Float, default=0.5)  # 0-1
    evidence_count = Column(Integer, default=0)
    last_assessed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="user_competencies")
    competency = relationship("Competency", back_populates="user_competencies")


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    external_course_id = Column(String(200), nullable=True, index=True)
    provider = Column(SAEnum(CourseProvider), default=CourseProvider.IGOT)
    title = Column(String(400), nullable=False)
    description = Column(Text)
    learning_outcomes = Column(JSON, default=list)
    competency_tags = Column(JSON, default=list)  # list of competency names
    tags = Column(JSON, default=list)
    difficulty = Column(String(50), default="Medium")  # Beginner/Intermediate/Advanced
    duration = Column(String(100))  # e.g. "4 Hours", "5 Days"
    language = Column(String(50), default="English")
    course_url = Column(String(500))
    launch_url = Column(String(500))
    mode = Column(String(100))  # Online, Offline, Blended
    source = Column(String(100), default="demo")  # demo | live | public
    last_synced_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    learning_activities = relationship("LearningActivity", back_populates="course")


# ---------------------------------------------------------------------------
# Learning
# ---------------------------------------------------------------------------

class LearningActivity(Base):
    __tablename__ = "learning_activities"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)
    external_course_id = Column(String(200), nullable=True)
    status = Column(SAEnum(LearningStatus), default=LearningStatus.ENROLLED)
    progress = Column(Float, default=0.0)  # 0-100
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="learning_activities")
    course = relationship("Course", back_populates="learning_activities")


# ---------------------------------------------------------------------------
# Assessment & Quiz
# ---------------------------------------------------------------------------

class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)
    assessment_type = Column(SAEnum(AssessmentType), default=AssessmentType.BASELINE)
    title = Column(String(300))
    score = Column(Float, nullable=True)  # 0-100
    competency_results = Column(JSON, default=dict)  # {competency: score}
    source_document = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="assessments")
    questions = relationship("Question", back_populates="assessment", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    question = Column(Text, nullable=False)
    option_a = Column(Text)
    option_b = Column(Text)
    option_c = Column(Text)
    option_d = Column(Text)
    correct_answer = Column(String(1))  # A/B/C/D
    explanation = Column(Text)
    difficulty = Column(String(20), default="Medium")
    competency = Column(String(200))
    source_reference = Column(String(200))
    user_answer = Column(String(1), nullable=True)
    is_correct = Column(Boolean, nullable=True)

    assessment = relationship("Assessment", back_populates="questions")


# ---------------------------------------------------------------------------
# Audit Log
# ---------------------------------------------------------------------------

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(200), nullable=False)
    resource = Column(String(200))
    details = Column(JSON, default=dict)
    ip_address = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="audit_logs")
