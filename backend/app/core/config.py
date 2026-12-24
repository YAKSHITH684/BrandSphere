from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "BrandSphere"
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database: PostgreSQL + pgvector in production; SQLite works out of the box locally.
    DATABASE_URL: str = "sqlite:///./brandsphere.db"

    # Authentication
    JWT_SECRET_KEY: str = "dev-only-change-me-brandsphere-secret-key-please-rotate-32b"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7

    # Groq API (backend-only; never returned to clients)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT_SECONDS: int = 45

    # RAG & Embeddings
    # Options: auto | sentence-transformers | local-hash
    EMBEDDING_PROVIDER: str = "local-hash"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    RAG_MIN_SCORE: float = 0.12
    RAG_TOP_K: int = 5
    RAG_CHUNK_SIZE: int = 750
    RAG_CHUNK_OVERLAP: int = 120

    # File Storage
    STORAGE_DIR: str = "./storage"
    MAX_UPLOAD_SIZE_MB: int = 10

    # Rate limits (requests per minute)
    AUTH_RATE_LIMIT_PER_MIN: int = 20
    AI_RATE_LIMIT_PER_MIN: int = 15

    # Optional: auto-seed the 3 demo logins on startup (useful for fresh cloud demos)
    SEED_DEMO_ON_STARTUP: bool = False

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql") or self.DATABASE_URL.startswith("postgres://")

    @property
    def groq_configured(self) -> bool:
        key = (self.GROQ_API_KEY or "").strip()
        return bool(key) and not key.startswith("replace_with_")

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        if not p.is_absolute():
            p = BACKEND_ROOT / p
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
