"""RETENX AI Assistant Endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ai_assistant.assistant import SUGGESTED_QUESTIONS, ask_retenx_ai
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.tables import User
from backend.app.schemas.schemas import AIAssistantRequest

router = APIRouter(prefix="/api/ai", tags=["RETENX AI Assistant"])


@router.post("/ask")
async def ask_assistant(
    req: AIAssistantRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await ask_retenx_ai(req.question, db)


@router.get("/suggestions")
def get_suggestions(current_user: User = Depends(get_current_user)):
    return {"suggested_questions": SUGGESTED_QUESTIONS}
