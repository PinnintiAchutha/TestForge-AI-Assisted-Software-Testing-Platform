"""Pydantic schemas for webhooks, CI/CD pipeline builds, GitHub Actions, and flaky quarantine."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class WebhookCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=160)
    provider: str = "github"
    target_url: str = Field(min_length=8, max_length=600)
    secret_token: Optional[str] = None
    events: List[str] = Field(default_factory=lambda: ["push", "pull_request", "test_run.completed"])
    is_active: bool = True


class WebhookOut(BaseModel):
    id: int
    project_id: int
    name: str
    provider: str
    target_url: str
    events: List[str] = []
    is_active: bool
    trigger_count: int
    last_triggered_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CIPipelineTriggerRequest(BaseModel):
    project_id: int
    provider: str = "github_actions"
    branch: str = "main"
    commit_sha: str = "HEAD"
    commit_message: Optional[str] = None
    event_type: str = "push"
    retry_limit: int = Field(default=1, ge=0, le=5)
    script_ids: List[int] = Field(default_factory=list)
    target_path: Optional[str] = None


class CIPipelineBuildOut(BaseModel):
    id: int
    project_id: int
    provider: str
    branch: str
    commit_sha: str
    commit_message: Optional[str] = None
    event_type: str
    status: str
    retry_attempts_used: int
    test_run_id: Optional[int] = None
    metadata_json: Dict[str, Any] = {}
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class FlakyQuarantineCreate(BaseModel):
    project_id: int
    test_name: str = Field(min_length=2, max_length=255)
    retry_limit: int = Field(default=2, ge=0, le=5)
    auto_retry_enabled: bool = True
    status: str = "quarantined"
    reason: Optional[str] = None


class FlakyQuarantineUpdate(BaseModel):
    retry_limit: Optional[int] = Field(default=None, ge=0, le=5)
    auto_retry_enabled: Optional[bool] = None
    status: Optional[str] = None
    reason: Optional[str] = None


class FlakyQuarantineOut(BaseModel):
    id: int
    project_id: int
    test_name: str
    flakiness_score: float
    fail_count: int
    pass_count: int
    retry_limit: int
    auto_retry_enabled: bool
    status: str
    reason: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}
