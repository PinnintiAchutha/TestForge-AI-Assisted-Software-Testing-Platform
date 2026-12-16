"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ai,
    api_testing,
    auth,
    browser_automation,
    bugs,
    ci_pipeline,
    coverage,
    data_driven,
    execution,
    governance,
    notifications,
    projects,
    quality_gates,
    reports,
    test_cases,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(test_cases.router)
api_router.include_router(ai.router)
api_router.include_router(execution.router)
api_router.include_router(browser_automation.router)
api_router.include_router(ci_pipeline.router)
api_router.include_router(api_testing.router)
api_router.include_router(bugs.router)
api_router.include_router(coverage.router)
api_router.include_router(data_driven.router)
api_router.include_router(reports.router)
api_router.include_router(quality_gates.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
api_router.include_router(governance.router)
