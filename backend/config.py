import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "StatSkill AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "statskill-ai-super-secret-key-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours

    # Database
    DATABASE_URL: str = "sqlite:///./statskill.db"

    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"]

    # File Upload
    UPLOAD_DIR: str = "backend/uploads"
    MAX_UPLOAD_SIZE_MB: int = 20

    # AI / LLM
    OPENAI_API_KEY: str = ""
    LLM_PROVIDER: str = "openai"  # openai | anthropic | local
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # iGOT Karmayogi
    IGOT_ENABLED: bool = False
    IGOT_API_BASE_URL: str = "https://igotkarmayogi.gov.in/api/v1"
    IGOT_CLIENT_ID: str = ""
    IGOT_CLIENT_SECRET: str = ""
    IGOT_API_KEY: str = ""
    IGOT_ENVIRONMENT: str = "sandbox"  # sandbox | production

    # Skill Gap Thresholds
    GAP_COMPETENT_MAX: int = 10
    GAP_MODERATE_MAX: int = 25
    GAP_HIGH_MAX: int = 40
    # > 40 = Critical

    # Recommendation Weights
    REC_WEIGHT_GAP: float = 0.35
    REC_WEIGHT_ROLE: float = 0.20
    REC_WEIGHT_SEMANTIC: float = 0.15
    REC_WEIGHT_CAREER: float = 0.10
    REC_WEIGHT_DEPT: float = 0.10
    REC_WEIGHT_DIFFICULTY: float = 0.05
    REC_WEIGHT_HISTORY: float = 0.05

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
