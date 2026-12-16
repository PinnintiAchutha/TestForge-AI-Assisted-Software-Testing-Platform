"""Pydantic schemas for Selenium & Playwright browser automation, POM generation, and flow execution."""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class UIElementSpec(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    selector_type: str = "css"  # css, xpath, testid, id, text
    selector: str = Field(min_length=1, max_length=300)
    element_type: str = "button"  # button, input, link, text, select


class POMGenerateRequest(BaseModel):
    page_name: str = Field(min_length=2, max_length=80)
    framework: str = "playwright"  # playwright | selenium
    base_url: str = "http://127.0.0.1:5173"
    elements: List[UIElementSpec] = Field(min_length=1)


class BrowserStepSpec(BaseModel):
    step_number: int = Field(ge=1)
    action: str  # goto, click, fill, select, wait_for, assert_text, assert_title, assert_element_exists, screenshot
    selector: Optional[str] = None
    value: Optional[str] = None
    timeout_ms: int = Field(default=5000, ge=500, le=60000)


class BrowserFlowCompileRequest(BaseModel):
    flow_name: str = Field(min_length=2, max_length=140)
    framework: str = "playwright"  # playwright | selenium
    browser_type: str = "chromium"  # chromium, firefox, webkit, chrome, edge
    headless: bool = True
    viewport_width: int = Field(default=1280, ge=320, le=3840)
    viewport_height: int = Field(default=720, ge=240, le=2160)
    target_url: str = Field(min_length=4, max_length=500)
    steps: List[BrowserStepSpec] = Field(min_length=1)


class BrowserFlowExecuteRequest(BrowserFlowCompileRequest):
    project_id: int
    save_as_script: bool = True
    execution_mode: str = "auto"  # auto | dom_probe | real_browser
    custom_html: Optional[str] = None  # optional inline HTML fixture for deterministic local testing


class BrowserCapabilitiesOut(BaseModel):
    selenium_installed: bool
    playwright_installed: bool
    pillow_installed: bool
    supported_frameworks: List[str]
    supported_actions: List[str]
    recommended_mode: str
    notes: Dict[str, str]
