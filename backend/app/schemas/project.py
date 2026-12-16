"""Pydantic schemas for projects, members, and activity timelines."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    key: str = Field(min_length=2, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")
    description: Optional[str] = None
    status: str = "active"
    repository_path: Optional[str] = None
    base_url: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = None
    status: Optional[str] = None
    repository_path: Optional[str] = None
    base_url: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class ProjectMemberAdd(BaseModel):
    user_id: int
    project_role: str = "contributor"


class ProjectMemberOut(BaseModel):
    id: int
    project_id: int
    user_id: int
    project_role: str
    assigned_at: datetime
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    role_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ProjectActivityOut(BaseModel):
    id: int
    project_id: int
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[int] = None
    summary: str
    details: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: int
    name: str
    key: str
    description: Optional[str] = None
    status: str
    repository_path: Optional[str] = None
    base_url: Optional[str] = None
    config: Dict[str, Any] = {}
    owner_id: int
    created_at: datetime
    updated_at: datetime
    member_count: int = 0
    test_case_count: int = 0
    open_bug_count: int = 0
    pass_rate: float = 0.0

    model_config = {"from_attributes": True}
