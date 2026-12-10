"""Authentication, Registration, and Demo Access Endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.models.tables import AuditLog, User
from backend.app.schemas.schemas import TokenResponse, UserLoginRequest, UserRegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
    }


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: UserRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=req.email.lower().strip(),
        full_name=req.full_name.strip(),
        hashed_password=hash_password(req.password),
        role="analyst",
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(AuditLog(user_id=user.id, action="USER_REGISTER", resource="users", details=f"Registered {user.email}"))
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.email, user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.post("/login", response_model=TokenResponse)
def login(req: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account inactive")

    token = create_access_token(subject=user.email, user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.post("/demo", response_model=TokenResponse)
def demo_login(db: Session = Depends(get_db)):
    """One-click demo analyst session for portfolio demonstration."""
    user = db.query(User).filter(User.email == "demo@retenx.ai").first()
    if not user:
        user = User(
            email="demo@retenx.ai",
            full_name="Hridyum Bindal (Demo Analyst)",
            hashed_password=hash_password("RetenxDemo2026!"),
            role="admin",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(subject=user.email, user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return _user_dict(current_user)
