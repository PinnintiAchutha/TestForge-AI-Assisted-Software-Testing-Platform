"""Authentication, user profile, password reset, and login activity routes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, verify_password
from app.models.user import LoginActivity, User
from app.schemas.auth import (
    LoginActivityOut,
    LoginRequest,
    PasswordChangeRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserOut,
    UserRegister,
    UserUpdate,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    return auth_service.register_user(db, payload, ip_address=ip)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return auth_service.authenticate_user(
        db,
        email_or_username=payload.email_or_username,
        password=payload.password,
        ip_address=ip,
        user_agent=ua,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    return auth_service.refresh_access_token(db, payload.refresh_token)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return auth_service.update_user_profile(db, current_user, payload, current_user, is_admin=False)


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    token = auth_service.initiate_password_reset(db, payload.email)
    # In local/dev mode without SMTP, return token hint for workflow completion
    return {
        "message": "If an account exists for that email, a password reset token has been generated.",
        "reset_token_preview": token,
    }


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    auth_service.complete_password_reset(db, payload.token, payload.new_password)
    return {"message": "Password reset successful"}


@router.get("/login-activities", response_model=List[LoginActivityOut])
def my_login_activities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(LoginActivity)
        .filter(LoginActivity.user_id == current_user.id)
        .order_by(LoginActivity.created_at.desc())
        .limit(30)
        .all()
    )


@router.get("/team-directory", response_model=List[UserOut])
def team_directory(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(User).filter(User.is_active.is_(True)).order_by(User.full_name).all()
