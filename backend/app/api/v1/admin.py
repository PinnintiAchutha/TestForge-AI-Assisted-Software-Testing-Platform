"""System Administration routes: users, roles, configs, audit logs, DB health, tasks, stats."""

import platform
import time
from typing import List

import psutil
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models.analytics import AIAnalysisResult, CoverageReport, Report
from app.models.api_testing import APICollection
from app.models.bug import BugReport
from app.models.execution import TestResult, TestRun
from app.models.project import Project
from app.models.system import AuditLog, BackgroundTask, SystemConfig
from app.models.test_management import TestCase
from app.models.user import Role, User
from app.schemas.auth import RoleOut, UserAdminCreate, UserOut, UserUpdate
from app.schemas.platform import (
    AuditLogOut,
    BackgroundTaskOut,
    SystemConfigOut,
    SystemConfigUpdate,
)
from app.services import auth_service, diagnostics_service
from app.services.audit_service import record_audit_log

settings = get_settings()
router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/users", response_model=List[UserOut])
def admin_list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("/users", response_model=UserOut, status_code=201)
def admin_create_user(
    payload: UserAdminCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    ip = request.client.host if request.client else None
    return auth_service.admin_create_user(db, payload, current_user, ip_address=ip)


@router.patch("/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return auth_service.update_user_profile(db, user, payload, current_user, is_admin=True)


@router.get("/roles", response_model=List[RoleOut])
def admin_list_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(Role).all()


@router.get("/configs", response_model=List[SystemConfigOut])
def list_configs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(SystemConfig).order_by(SystemConfig.key).all()


@router.patch("/configs/{key}", response_model=SystemConfigOut)
def upsert_config(
    key: str,
    payload: SystemConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    cfg = db.query(SystemConfig).filter(SystemConfig.key == key).first()
    if not cfg:
        cfg = SystemConfig(
            key=key,
            value=payload.value,
            description=payload.description,
            updated_by=current_user.id,
        )
        db.add(cfg)
    else:
        cfg.value = payload.value
        if payload.description is not None:
            cfg.description = payload.description
        cfg.updated_by = current_user.id

    record_audit_log(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="admin.config_update",
        resource_type="system_config",
        resource_id=key,
        details={"value": payload.value},
    )
    db.commit()
    db.refresh(cfg)
    return cfg


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()


@router.get("/background-tasks", response_model=List[BackgroundTaskOut])
def list_background_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "qa_engineer"])),
):
    return db.query(BackgroundTask).order_by(BackgroundTask.created_at.desc()).limit(50).all()


@router.get("/health")
def system_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    t0 = time.perf_counter()
    db.execute(text("SELECT 1"))
    db_latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    mem = psutil.virtual_memory()
    return {
        "status": "healthy",
        "database": {
            "engine": "SQLite" if settings.DATABASE_URL.startswith("sqlite") else "PostgreSQL",
            "status": "connected",
            "latency_ms": db_latency_ms,
        },
        "system": {
            "os": platform.system(),
            "python_version": platform.python_version(),
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_used_percent": mem.percent,
        },
        "celery_enabled": settings.CELERY_ENABLED,
    }


@router.get("/diagnostics")
def runtime_diagnostics(
    current_user: User = Depends(require_roles(["admin"])),
):
    return diagnostics_service.collect_environment_diagnostics()


@router.get("/stats")
def application_usage_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "project_manager"])),
):
    return {
        "users_total": db.query(User).count(),
        "users_active": db.query(User).filter(User.is_active.is_(True)).count(),
        "projects_total": db.query(Project).count(),
        "test_cases_total": db.query(TestCase).count(),
        "test_runs_total": db.query(TestRun).count(),
        "test_results_total": db.query(TestResult).count(),
        "bug_reports_total": db.query(BugReport).count(),
        "api_collections_total": db.query(APICollection).count(),
        "coverage_reports_total": db.query(CoverageReport).count(),
        "ai_analyses_total": db.query(AIAnalysisResult).count(),
        "reports_generated_total": db.query(Report).count(),
    }
