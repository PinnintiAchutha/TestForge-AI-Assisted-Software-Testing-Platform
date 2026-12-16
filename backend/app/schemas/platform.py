"""Pydantic schemas for automated execution, API testing, bugs, AI, coverage, reports, and admin."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- Automated Execution ---
class TestScriptCreate(BaseModel):
    project_id: int
    test_case_id: Optional[int] = None
    name: str = Field(min_length=2, max_length=180)
    framework: str = "pytest"  # pytest, selenium, playwright, httpx
    file_path: Optional[str] = None
    script_content: str = Field(min_length=5)
    timeout_seconds: int = Field(default=60, ge=5, le=600)


class TestScriptUpdate(BaseModel):
    name: Optional[str] = None
    framework: Optional[str] = None
    file_path: Optional[str] = None
    script_content: Optional[str] = None
    timeout_seconds: Optional[int] = Field(default=None, ge=5, le=600)


class TestScriptOut(BaseModel):
    id: int
    project_id: int
    test_case_id: Optional[int] = None
    name: str
    framework: str
    file_path: Optional[str] = None
    script_content: str
    timeout_seconds: int
    is_validated: bool
    validation_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TestRunCreate(BaseModel):
    project_id: int
    test_suite_id: Optional[int] = None
    name: str = Field(min_length=2, max_length=200)
    framework: str = "pytest"
    script_ids: List[int] = Field(default_factory=list)
    target_path: Optional[str] = None
    parallel_workers: int = Field(default=1, ge=1, le=8)
    timeout_seconds: int = Field(default=60, ge=5, le=600)
    run_in_background: bool = False


class TestResultOut(BaseModel):
    id: int
    test_run_id: int
    test_case_id: Optional[int] = None
    test_script_id: Optional[int] = None
    test_name: str
    status: str
    duration_ms: float
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    stdout: Optional[str] = None
    screenshot_path: Optional[str] = None
    metadata_json: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class TestRunOut(BaseModel):
    id: int
    project_id: int
    test_suite_id: Optional[int] = None
    name: str
    trigger_type: str
    framework: str
    status: str
    parallel_workers: int
    timeout_seconds: int
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    duration_seconds: float
    execution_log: Optional[str] = None
    triggered_by: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    results: List[TestResultOut] = []

    model_config = {"from_attributes": True}


class ScheduledJobCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=180)
    framework: str = "pytest"
    target_path: Optional[str] = None
    script_ids: List[int] = Field(default_factory=list)
    interval_minutes: int = Field(default=60, ge=1, le=43200)
    is_active: bool = True


class ScheduledJobOut(BaseModel):
    id: int
    project_id: int
    name: str
    framework: str
    target_path: Optional[str] = None
    script_ids: List[int] = []
    interval_minutes: int
    is_active: bool
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- API Testing ---
class APICollectionCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=180)
    description: Optional[str] = None
    base_url: Optional[str] = None
    default_headers: Dict[str, str] = Field(default_factory=dict)


class APICollectionOut(BaseModel):
    id: int
    project_id: int
    name: str
    description: Optional[str] = None
    base_url: Optional[str] = None
    default_headers: Dict[str, Any] = {}
    created_at: datetime
    request_count: int = 0

    model_config = {"from_attributes": True}


class APIRequestCreate(BaseModel):
    collection_id: int
    name: str = Field(min_length=2, max_length=180)
    method: str = "GET"
    url: str = Field(min_length=1, max_length=800)
    headers: Dict[str, str] = Field(default_factory=dict)
    query_params: Dict[str, Any] = Field(default_factory=dict)
    body_json: Optional[Dict[str, Any]] = None
    expected_status: int = 200
    max_response_time_ms: int = 2000
    response_schema: Optional[Dict[str, Any]] = None


class APIRequestOut(BaseModel):
    id: int
    collection_id: int
    name: str
    method: str
    url: str
    headers: Dict[str, Any] = {}
    query_params: Dict[str, Any] = {}
    body_json: Optional[Dict[str, Any]] = None
    expected_status: int
    max_response_time_ms: int
    response_schema: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class APIExecutionHistoryOut(BaseModel):
    id: int
    api_request_id: int
    status_code: Optional[int] = None
    response_time_ms: float
    passed: bool
    status_valid: bool
    schema_valid: bool
    response_time_valid: bool
    response_headers: Dict[str, Any] = {}
    response_body: Optional[str] = None
    validation_errors: List[str] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Bugs ---
class BugCreate(BaseModel):
    project_id: int
    test_result_id: Optional[int] = None
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5)
    steps_to_reproduce: Optional[str] = None
    environment: Optional[str] = None
    severity: str = "major"
    priority: str = "high"
    category: str = "functional"
    assignee_id: Optional[int] = None


class BugUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    steps_to_reproduce: Optional[str] = None
    environment: Optional[str] = None
    status: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    assignee_id: Optional[int] = None
    status_note: Optional[str] = None


class BugCommentCreate(BaseModel):
    content: str = Field(min_length=1)


class BugCommentOut(BaseModel):
    id: int
    bug_id: int
    author_id: Optional[int] = None
    author_name: Optional[str] = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class BugStatusHistoryOut(BaseModel):
    id: int
    bug_id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by: Optional[int] = None
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BugAttachmentOut(BaseModel):
    id: int
    bug_id: int
    filename: str
    content_type: str
    file_size: int
    created_at: datetime

    model_config = {"from_attributes": True}


class BugOut(BaseModel):
    id: int
    project_id: int
    test_result_id: Optional[int] = None
    bug_key: str
    title: str
    description: str
    steps_to_reproduce: Optional[str] = None
    environment: Optional[str] = None
    status: str
    severity: str
    priority: str
    category: str
    root_cause_suggestion: Optional[str] = None
    debugging_steps: List[str] = []
    is_flaky_suspected: bool
    duplicate_of_id: Optional[int] = None
    reporter_id: Optional[int] = None
    assignee_id: Optional[int] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    comments: List[BugCommentOut] = []
    status_history: List[BugStatusHistoryOut] = []
    attachments: List[BugAttachmentOut] = []

    model_config = {"from_attributes": True}


# --- AI Requests ---
class AIGenerateTestsRequest(BaseModel):
    project_id: int
    requirement_id: Optional[int] = None
    requirement_text: Optional[str] = None
    module_name: Optional[str] = None
    include_types: List[str] = Field(
        default_factory=lambda: ["positive", "negative", "boundary", "equivalence", "edge_case"]
    )
    save_to_project: bool = True


class AIPrioritizationRequest(BaseModel):
    project_id: int
    changed_modules: List[str] = Field(default_factory=list)


# --- Coverage ---
class CoverageAnalyzeRequest(BaseModel):
    project_id: int
    target_path: str
    test_path: Optional[str] = None


class CoverageReportOut(BaseModel):
    id: int
    project_id: int
    target_path: str
    line_coverage: float
    branch_coverage: float
    total_statements: int
    covered_statements: int
    missing_statements: int
    module_breakdown: List[Dict[str, Any]] = []
    uncovered_modules: List[str] = []
    recommendations: List[str] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    title: str = Field(min_length=2, max_length=220)
    report_type: str = "project"  # project, execution, bug_analytics, coverage, quality_scorecard, weekly, monthly
    report_format: str = "json"  # json, pdf, csv, xlsx


class ReportOut(BaseModel):
    id: int
    project_id: Optional[int] = None
    title: str
    report_type: str
    report_format: str
    file_path: Optional[str] = None
    summary_data: Dict[str, Any] = {}
    generated_by: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Notifications & Admin ---
class NotificationOut(BaseModel):
    id: int
    user_id: int
    category: str
    title: str
    message: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationPreferenceUpdate(BaseModel):
    on_execution_complete: Optional[bool] = None
    on_test_failure: Optional[bool] = None
    on_bug_assigned: Optional[bool] = None
    on_project_activity: Optional[bool] = None


class NotificationPreferenceOut(BaseModel):
    user_id: int
    on_execution_complete: bool
    on_test_failure: bool
    on_bug_assigned: bool
    on_project_activity: bool

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    ip_address: Optional[str] = None
    details: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class SystemConfigUpdate(BaseModel):
    value: str
    description: Optional[str] = None


class SystemConfigOut(BaseModel):
    id: int
    key: str
    value: str
    value_type: str
    description: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class BackgroundTaskOut(BaseModel):
    id: int
    task_uid: str
    task_type: str
    status: str
    payload: Dict[str, Any] = {}
    result: Dict[str, Any] = {}
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}
