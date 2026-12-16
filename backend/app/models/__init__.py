"""ORM model registry exports."""

from app.models.analytics import AIAnalysisResult, CoverageReport, Report
from app.models.api_testing import APICollection, APIExecutionHistory, APIRequest
from app.models.bug import BugAttachment, BugComment, BugReport, BugStatusHistory
from app.models.ci_automation import CIPipelineBuild, FlakyQuarantine, WebhookEndpoint
from app.models.data_driven import ParameterizedRun, TestDataset
from app.models.execution import ScheduledJob, TestResult, TestRun, TestScript
from app.models.project import Project, ProjectActivity, ProjectMember
from app.models.security_governance import ProjectRoleOverride, SecurityEvent, UserSession
from app.models.system import (
    AuditLog,
    BackgroundTask,
    Notification,
    NotificationPreference,
    SystemConfig,
)
from app.models.test_management import (
    Requirement,
    TestCase,
    TestCaseVersion,
    TestStep,
    TestSuite,
    TestSuiteCase,
)
from app.models.user import (
    LoginActivity,
    PasswordResetToken,
    Permission,
    Role,
    User,
    role_permissions,
)

__all__ = [
    "Role",
    "Permission",
    "role_permissions",
    "User",
    "LoginActivity",
    "PasswordResetToken",
    "Project",
    "ProjectMember",
    "ProjectActivity",
    "ProjectRoleOverride",
    "UserSession",
    "SecurityEvent",
    "Requirement",
    "TestCase",
    "TestStep",
    "TestCaseVersion",
    "TestSuite",
    "TestSuiteCase",
    "TestScript",
    "TestRun",
    "TestResult",
    "ScheduledJob",
    "BugReport",
    "BugComment",
    "BugAttachment",
    "BugStatusHistory",
    "TestDataset",
    "ParameterizedRun",
    "WebhookEndpoint",
    "CIPipelineBuild",
    "FlakyQuarantine",
    "CoverageReport",
    "AIAnalysisResult",
    "Report",
    "APICollection",
    "APIRequest",
    "APIExecutionHistory",
    "Notification",
    "NotificationPreference",
    "AuditLog",
    "SystemConfig",
    "BackgroundTask",
]
