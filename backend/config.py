"""InsightIQ Backend Configuration Settings."""

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    PROJECT_NAME: str = "InsightIQ API"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    
    # CORS Configuration
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ]
    if "*" not in CORS_ORIGINS and os.getenv("ALLOW_ALL_CORS", "true").lower() == "true":
        CORS_ORIGINS.append("*")

    # Ingestion Constraints
    MAX_FILE_SIZE_BYTES: int = int(os.getenv("MAX_FILE_SIZE_BYTES", str(25 * 1024 * 1024)))  # 25 MB

    # Rate Limiting (Simple in-memory token bucket per client IP)
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))

    # Gemini API Key
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")

    # Supabase PostgreSQL & Storage Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_STORAGE_BUCKET: str = os.getenv("SUPABASE_STORAGE_BUCKET", "insightiq_datasets")

    # JWT & Authentication (M3)
    JWT_SECRET: str = os.getenv("JWT_SECRET", "insightiq-secret-key-32-chars-long-development-only-2026")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours



settings = Settings()
