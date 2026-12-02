from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import api_router

app = FastAPI(
    title="AI-Powered Customer Support Management System",
    description="Customer support platform with AI/RAG, SLA, and role-based access control.",
    version="1.0.0",
)

if settings.APP_ENV != "development" and settings.JWT_SECRET == "CHANGE_ME_IN_PRODUCTION":
    raise RuntimeError(
        "Refusing to start: JWT_SECRET is still the default placeholder. "
        "Set JWT_SECRET in the environment when APP_ENV is not development."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"service": "AI-Powered Customer Support Management System", "version": "1.0.0"}
