import os
from functools import lru_cache

from pydantic_settings import BaseSettings

# Absolute upload directory rooted at the backend package so it resolves
# correctly regardless of the working directory uvicorn is launched from.
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    APP_ENV: str = "development"
    DATABASE_URL: str = "postgresql+psycopg://css_user:css_password@localhost:5432/css_db"
    JWT_SECRET: str = "CHANGE_ME_IN_PRODUCTION"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    N8N_WEBHOOK_BASE_URL: str = ""
    N8N_WEBHOOK_SECRET: str = ""
    N8N_API_KEY: str = ""
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = os.path.join(BACKEND_DIR, "uploads")

    # LLM provider selection: "ollama" (the only supported provider)
    LLM_PROVIDER: str = "ollama"
    # Ollama (local LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_TIMEOUT_SECONDS: int = 60

    # RAG retrieval configuration
    RAG_SIMILARITY_THRESHOLD: float = 0.30
    RAG_TOP_K: int = 5

    # Power BI (optional)
    POWERBI_TENANT_ID: str = ""
    POWERBI_CLIENT_ID: str = ""
    POWERBI_CLIENT_SECRET: str = ""
    POWERBI_EMBED_URL: str = ""
    POWERBI_DATASET_ID: str = ""
    POWERBI_REPORT_ID: str = ""

    # Email/SMTP configuration
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_SENDER_EMAIL: str = ""
    SMTP_SENDER_NAME: str = "Customer Support System"
    SMTP_USE_TLS: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
