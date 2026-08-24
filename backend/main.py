"""
StatSkill AI — FastAPI Backend Entry Point
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.config import settings
from backend.database import engine, Base

# Import all models to ensure table creation
from backend.models import (
    User, Organization, JobRole, CompetencyDomain, Competency,
    RoleCompetencyRequirement, UserCompetency, Course, LearningActivity,
    Assessment, Question, AuditLog
)

# Import routers
from backend.routers import auth, onboarding, competency, recommendations, quiz, admin, igot, assistant, baseline

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="StatSkill AI API",
    description="AI-Enabled Skill Intelligence & Adaptive Learning Platform for India's Official Statistical System",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(competency.router)
app.include_router(recommendations.router)
app.include_router(quiz.router)
app.include_router(admin.router)
app.include_router(igot.router)
app.include_router(assistant.router)
app.include_router(baseline.router)

# Serve uploads (internal only; not for public access)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

@app.get("/api/health")
def health():
    return {"status": "healthy", "app": settings.APP_NAME, "version": settings.APP_VERSION}

@app.get("/api/igot/info")
def igot_public_info():
    """Public info about iGOT integration mode."""
    from backend.services.igot.client import get_igot_client
    return get_igot_client().get_status()
