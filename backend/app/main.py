"""RETENX FastAPI Application Entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import (
    routes_ai,
    routes_analytics,
    routes_auth,
    routes_ml,
    routes_optimization,
    routes_reports,
)
from backend.app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="RETENX — Customer Intelligence & Revenue Optimization API",
    version="1.0.0",
    description="Enterprise customer intelligence, churn prediction, SHAP explainability, SciPy MILP retention optimization, and grounded AI assistant.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router)
app.include_router(routes_analytics.router)
app.include_router(routes_ml.router)
app.include_router(routes_optimization.router)
app.include_router(routes_ai.router)
app.include_router(routes_reports.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "ai_mode": "gemini" if bool(settings.GEMINI_API_KEY) else "offline_analytical_assistant",
    }
