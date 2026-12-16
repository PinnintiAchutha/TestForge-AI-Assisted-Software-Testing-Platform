"""Browser automation routes for Selenium & Playwright POM generation, script compilation, and execution."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.user import User
from app.schemas.browser import (
    BrowserCapabilitiesOut,
    BrowserFlowCompileRequest,
    BrowserFlowExecuteRequest,
    POMGenerateRequest,
)
from app.services import browser_automation

router = APIRouter(prefix="/browser", tags=["Browser Automation (Selenium & Playwright)"])


@router.get("/capabilities", response_model=BrowserCapabilitiesOut)
def get_capabilities(current_user: User = Depends(get_current_user)):
    return browser_automation.inspect_browser_capabilities()


@router.post("/generate-pom")
def generate_pom(
    payload: POMGenerateRequest,
    current_user: User = Depends(require_permission("execution:run")),
):
    return browser_automation.generate_page_object_model(payload)


@router.post("/compile-flow")
def compile_flow(
    payload: BrowserFlowCompileRequest,
    current_user: User = Depends(require_permission("execution:run")),
):
    return browser_automation.compile_browser_flow_to_script(payload)


@router.post("/execute-flow")
def execute_flow(
    payload: BrowserFlowExecuteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return browser_automation.execute_browser_flow(db, payload, current_user)
