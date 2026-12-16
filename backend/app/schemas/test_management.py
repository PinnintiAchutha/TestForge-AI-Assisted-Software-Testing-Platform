"""Pydantic schemas for requirements, test cases, steps, versions, and test suites."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RequirementCreate(BaseModel):
    project_id: int
    title: str = Field(min_length=3, max_length=220)
    description: str = Field(min_length=10)
    module_name: Optional[str] = None
    category: str = "functional"
    priority: str = "medium"
    business_impact: int = Field(default=3, ge=1, le=5)


class RequirementUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    module_name: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    business_impact: Optional[int] = Field(default=None, ge=1, le=5)


class RequirementOut(BaseModel):
    id: int
    project_id: int
    title: str
    description: str
    module_name: Optional[str] = None
    category: str
    priority: str
    business_impact: int
    extracted_keywords: List[str] = []
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TestStepIn(BaseModel):
    step_number: int = Field(ge=1)
    action: str = Field(min_length=1)
    test_data: Optional[str] = None
    expected_result: str = Field(min_length=1)


class TestStepOut(TestStepIn):
    id: int

    model_config = {"from_attributes": True}


class TestCaseCreate(BaseModel):
    project_id: int
    requirement_id: Optional[int] = None
    title: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    preconditions: Optional[str] = None
    expected_result: str = Field(min_length=2)
    category: str = "functional"
    test_type: str = "positive"
    priority: str = "medium"
    severity: str = "major"
    status: str = "active"
    is_automated: bool = False
    ai_generated: bool = False
    tags: List[str] = Field(default_factory=list)
    steps: List[TestStepIn] = Field(default_factory=list)


class TestCaseUpdate(BaseModel):
    requirement_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    preconditions: Optional[str] = None
    expected_result: Optional[str] = None
    category: Optional[str] = None
    test_type: Optional[str] = None
    priority: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    is_automated: Optional[bool] = None
    tags: Optional[List[str]] = None
    steps: Optional[List[TestStepIn]] = None
    change_note: Optional[str] = None


class TestCaseVersionOut(BaseModel):
    id: int
    test_case_id: int
    version_number: int
    snapshot: Dict[str, Any]
    change_note: Optional[str] = None
    changed_by: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TestCaseOut(BaseModel):
    id: int
    project_id: int
    requirement_id: Optional[int] = None
    code: str
    title: str
    description: Optional[str] = None
    preconditions: Optional[str] = None
    expected_result: str
    category: str
    test_type: str
    priority: str
    severity: str
    status: str
    is_automated: bool
    ai_generated: bool
    quality_score: float
    priority_score: float
    tags: List[str] = []
    version: int
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    steps: List[TestStepOut] = []

    model_config = {"from_attributes": True}


class TestSuiteCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=180)
    description: Optional[str] = None
    suite_type: str = "regression"
    test_case_ids: List[int] = Field(default_factory=list)


class TestSuiteUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    suite_type: Optional[str] = None
    test_case_ids: Optional[List[int]] = None


class TestSuiteOut(BaseModel):
    id: int
    project_id: int
    name: str
    description: Optional[str] = None
    suite_type: str
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    test_case_ids: List[int] = []
    test_case_count: int = 0

    model_config = {"from_attributes": True}
