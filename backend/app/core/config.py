import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_ENV: str = "development"
    DATABASE_URL: str = "postgresql+psycopg://css_user:css_password@localhost:5432/css_db"
    GROQ_API_KEY: str = ""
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
    UPLOAD_DIR: str = "backend/uploads"
    GROQ_MODEL: str = "llama-3.1-8b-instant"

    # LLM provider selection: "groq", "ollama", or "openrouter"
    LLM_PROVIDER: str = "groq"
    # Ollama (optional local LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_TIMEOUT_SECONDS: int = 60

    # OpenRouter LLM provider configuration (read from environment variables)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_API_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "meta-llama/llama-3.1-8b-instruct:free"
    OPENROUTER_TIMEOUT_SECONDS: int = 60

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

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
