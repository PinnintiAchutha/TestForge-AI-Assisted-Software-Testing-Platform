"""Pydantic schemas for authentication, users, roles, and permissions."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class PermissionOut(BaseModel):
    id: int
    code: str
    name: str
    module: str

    model_config = {"from_attributes": True}


class RoleOut(BaseModel):
    id: int
    name: str
    display_name: str
    description: Optional[str] = None
    permissions: List[PermissionOut] = []

    model_config = {"from_attributes": True}


class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=150)
    job_title: Optional[str] = None


class UserRegister(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role_name: Optional[str] = "qa_engineer"


class UserAdminCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role_name: str = "qa_engineer"
    is_active: bool = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    job_title: Optional[str] = None
    avatar_color: Optional[str] = None
    role_name: Optional[str] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    job_title: Optional[str] = None
    avatar_color: str
    is_active: bool
    role: RoleOut
    last_login_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email_or_username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class LoginActivityOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    email_attempted: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    failure_reason: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
