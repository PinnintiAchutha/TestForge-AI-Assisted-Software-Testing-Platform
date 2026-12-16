"""Authentication, RBAC role seeding, user profile, and password reset services."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.system import NotificationPreference
from app.models.user import LoginActivity, PasswordResetToken, Permission, Role, User
from app.schemas.auth import UserAdminCreate, UserRegister, UserUpdate
from app.services.audit_service import record_audit_log

DEFAULT_PERMISSIONS = [
    ("projects:read", "View Projects", "projects"),
    ("projects:write", "Manage Projects", "projects"),
    ("test_cases:read", "View Test Cases", "test_cases"),
    ("test_cases:write", "Manage Test Cases", "test_cases"),
    ("ai:execute", "Run AI Analysis & Generation", "ai"),
    ("execution:run", "Execute Automated Tests", "execution"),
    ("api_testing:run", "Manage & Run API Tests", "api_testing"),
    ("bugs:read", "View Bug Reports", "bugs"),
    ("bugs:write", "Manage Bug Reports", "bugs"),
    ("coverage:analyze", "Run Coverage Analysis", "coverage"),
    ("reports:generate", "Generate & Export Reports", "reports"),
    ("admin:manage", "System Administration", "admin"),
]

ROLE_DEFINITIONS: Dict[str, Tuple[str, str, List[str]]] = {
    "admin": (
        "Administrator",
        "Full system access including user, role, security, and configuration management.",
        [p[0] for p in DEFAULT_PERMISSIONS],
    ),
    "qa_engineer": (
        "QA Engineer",
        "Manage test cases, suites, AI generation, automated executions, API testing, and bugs.",
        [
            "projects:read",
            "test_cases:read",
            "test_cases:write",
            "ai:execute",
            "execution:run",
            "api_testing:run",
            "bugs:read",
            "bugs:write",
            "coverage:analyze",
            "reports:generate",
        ],
    ),
    "developer": (
        "Developer",
        "View projects and test cases, run tests and coverage, and resolve assigned bugs.",
        [
            "projects:read",
            "test_cases:read",
            "execution:run",
            "api_testing:run",
            "bugs:read",
            "bugs:write",
            "coverage:analyze",
            "reports:generate",
        ],
    ),
    "project_manager": (
        "Project Manager",
        "Manage projects, teams, priorities, reports, and quality analytics.",
        [
            "projects:read",
            "projects:write",
            "test_cases:read",
            "ai:execute",
            "bugs:read",
            "bugs:write",
            "coverage:analyze",
            "reports:generate",
        ],
    ),
}


def ensure_roles_and_permissions(db: Session) -> None:
    """Idempotently seed standard RBAC roles and permissions."""
    perm_map: Dict[str, Permission] = {}
    for code, name, module in DEFAULT_PERMISSIONS:
        perm = db.query(Permission).filter(Permission.code == code).first()
        if not perm:
            perm = Permission(code=code, name=name, module=module, description=name)
            db.add(perm)
            db.flush()
        perm_map[code] = perm

    for role_name, (display_name, desc, perm_codes) in ROLE_DEFINITIONS.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, display_name=display_name, description=desc)
            db.add(role)
            db.flush()
        role.permissions = [perm_map[c] for c in perm_codes if c in perm_map]

    db.commit()


def register_user(db: Session, data: UserRegister, ip_address: Optional[str] = None) -> User:
    """Register a new user account."""
    ensure_roles_and_permissions(db)

    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")

    allowed_self_roles = {"qa_engineer", "developer", "project_manager"}
    requested_role = data.role_name if data.role_name in allowed_self_roles else "qa_engineer"
    role = db.query(Role).filter(Role.name == requested_role).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role specified")

    user = User(
        email=data.email.lower(),
        username=data.username,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role_id=role.id,
        job_title=data.job_title or role.display_name,
        avatar_color="#3b82f6",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(NotificationPreference(user_id=user.id))
    record_audit_log(
        db,
        user_id=user.id,
        username=user.username,
        action="user.register",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip_address,
        details={"role": role.name},
    )
    db.commit()
    db.refresh(user)
    return user


def admin_create_user(db: Session, data: UserAdminCreate, actor: User, ip_address: Optional[str] = None) -> User:
    """Create a user with any role via admin action."""
    ensure_roles_and_permissions(db)
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")

    role = db.query(Role).filter(Role.name == data.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Unknown role: {data.role_name}")

    user = User(
        email=data.email.lower(),
        username=data.username,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role_id=role.id,
        job_title=data.job_title or role.display_name,
        is_active=data.is_active,
    )
    db.add(user)
    db.flush()
    db.add(NotificationPreference(user_id=user.id))
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="admin.user_create",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip_address,
        details={"created_username": user.username, "role": role.name},
    )
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(
    db: Session,
    *,
    email_or_username: str,
    password: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> Dict:
    """Authenticate user credentials, record login activity, and issue JWT pair."""
    identifier = email_or_username.strip()
    user = (
        db.query(User)
        .filter((User.email == identifier.lower()) | (User.username == identifier))
        .first()
    )

    if not user or not verify_password(password, user.password_hash):
        db.add(
            LoginActivity(
                user_id=user.id if user else None,
                email_attempted=identifier,
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                failure_reason="Invalid credentials",
            )
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email/username or password")

    if not user.is_active:
        db.add(
            LoginActivity(
                user_id=user.id,
                email_attempted=identifier,
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                failure_reason="Account disabled",
            )
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled")

    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        LoginActivity(
            user_id=user.id,
            email_attempted=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            success=True,
        )
    )
    db.commit()
    db.refresh(user)

    access_token = create_token(
        subject=str(user.id),
        token_type="access",
        extra_claims={"role": user.role.name, "username": user.username},
    )
    refresh_token = create_token(subject=str(user.id), token_type="refresh")
    return {"access_token": access_token, "refresh_token": refresh_token, "user": user}


def refresh_access_token(db: Session, refresh_token: str) -> Dict:
    """Validate refresh token and return fresh access and refresh tokens."""
    payload = decode_token(refresh_token, expected_type="refresh")
    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    new_access = create_token(
        subject=str(user.id),
        token_type="access",
        extra_claims={"role": user.role.name, "username": user.username},
    )
    new_refresh = create_token(subject=str(user.id), token_type="refresh")
    return {"access_token": new_access, "refresh_token": new_refresh, "user": user}


def initiate_password_reset(db: Session, email: str) -> Optional[str]:
    """Create a password reset token for an existing active user."""
    user = db.query(User).filter(User.email == email.lower()).first()
    if not user:
        return None
    token_str = secrets.token_urlsafe(32)
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token=token_str,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        used=False,
    )
    db.add(reset_entry)
    record_audit_log(
        db,
        user_id=user.id,
        username=user.username,
        action="user.password_reset_requested",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    return token_str


def complete_password_reset(db: Session, token: str, new_password: str) -> None:
    """Verify reset token and update password."""
    entry = db.query(PasswordResetToken).filter(PasswordResetToken.token == token, PasswordResetToken.used.is_(False)).first()
    if not entry:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token")

    expires_at = entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Password reset token has expired")

    user = db.query(User).filter(User.id == entry.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = hash_password(new_password)
    entry.used = True
    record_audit_log(
        db,
        user_id=user.id,
        username=user.username,
        action="user.password_reset_completed",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()


def update_user_profile(db: Session, user: User, updates: UserUpdate, actor: User, is_admin: bool = False) -> User:
    """Update user profile or admin-controlled fields."""
    if updates.full_name is not None:
        user.full_name = updates.full_name
    if updates.job_title is not None:
        user.job_title = updates.job_title
    if updates.avatar_color is not None:
        user.avatar_color = updates.avatar_color

    if is_admin:
        if updates.role_name is not None:
            role = db.query(Role).filter(Role.name == updates.role_name).first()
            if not role:
                raise HTTPException(status_code=400, detail="Invalid role name")
            user.role_id = role.id
        if updates.is_active is not None:
            user.is_active = updates.is_active

    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="user.update",
        resource_type="user",
        resource_id=str(user.id),
        details=updates.model_dump(exclude_none=True),
    )
    db.commit()
    db.refresh(user)
    return user
