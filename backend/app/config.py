import os
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings


IS_VERCEL = bool(os.getenv("VERCEL"))
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = Path("/tmp/findit_uploads") if IS_VERCEL else (BASE_DIR / "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / "demo").mkdir(parents=True, exist_ok=True)

DEFAULT_DB_URL = (
    "sqlite:////tmp/findit_ai.db"
    if IS_VERCEL
    else f"sqlite:///{(BASE_DIR / 'findit_ai.db').as_posix()}"
)


class Settings(BaseSettings):
    APP_NAME: str = "FindIt AI"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "findit-ai-hackathon-dev-secret-key-2026-change-in-prod"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    DATABASE_URL: str = DEFAULT_DB_URL
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    ENABLE_EMAIL_SIMULATION: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_gemini_configured(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key and not key.startswith("your-"))

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
