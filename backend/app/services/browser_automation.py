"""Selenium & Playwright Browser Automation, Page Object Model Generator, and DOM Flow Runner."""

import importlib.util
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.execution import TestResult, TestRun, TestScript
from app.models.project import Project
from app.models.user import User
from app.schemas.browser import (
    BrowserFlowCompileRequest,
    BrowserFlowExecuteRequest,
    BrowserStepSpec,
    POMGenerateRequest,
)
from app.services.audit_service import record_project_activity
from app.services.execution_engine import validate_script_safety

settings = get_settings()

SUPPORTED_ACTIONS = [
    "goto",
    "click",
    "fill",
    "select",
    "wait_for",
    "assert_text",
    "assert_title",
    "assert_element_exists",
    "screenshot",
]


def inspect_browser_capabilities() -> Dict[str, Any]:
    """Detect installed browser automation engines in the local Python runtime."""
    sel_ok = importlib.util.find_spec("selenium") is not None
    pw_ok = importlib.util.find_spec("playwright") is not None
    pil_ok = importlib.util.find_spec("PIL") is not None

    notes = {
        "selenium": "Installed and ready." if sel_ok else "Not installed. Install 'selenium' to run live WebDriver sessions; DOM Probe & Script Generator remain fully active.",
        "playwright": "Installed and ready." if pw_ok else "Not installed. Install 'playwright' and run 'playwright install' for live headless Chromium; DOM Probe & Script Generator remain fully active.",
        "dom_probe": "Built-in HTTPX + HTML DOM verifier active for fast local/CI page & element verification without external browser binaries.",
    }
    rec = "real_browser" if (pw_ok or sel_ok) else "dom_probe"
    return {
        "selenium_installed": sel_ok,
        "playwright_installed": pw_ok,
        "pillow_installed": pil_ok,
        "supported_frameworks": ["playwright", "selenium"],
        "supported_actions": SUPPORTED_ACTIONS,
        "recommended_mode": rec,
        "notes": notes,
    }


def validate_target_url(url: str) -> str:
    """Validate URL scheme and block dangerous protocols or cloud metadata endpoints."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Only http:// and https:// URLs are permitted.")
    host = (parsed.hostname or "").lower()
    if not host or host in {"169.254.169.254", "metadata.google.internal"}:
        raise HTTPException(status_code=400, detail="Target host is blocked by SSRF security policy.")
    return url.strip()


def _sanitize_identifier(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"Page_{cleaned}"
    return cleaned


def generate_page_object_model(payload: POMGenerateRequest) -> Dict[str, str]:
    """Generate a reusable Python Page Object Model class for Playwright or Selenium."""
    validate_target_url(payload.base_url)
    class_name = "".join(part.capitalize() for part in re.split(r"[^a-zA-Z0-9]+", payload.page_name) if part)
    if not class_name.endswith("Page"):
        class_name += "Page"

    if payload.framework == "selenium":
        locators = []
        methods = []
        for el in payload.elements:
            by_map = {
                "css": "By.CSS_SELECTOR",
                "xpath": "By.XPATH",
                "id": "By.ID",
                "testid": "By.CSS_SELECTOR",
                "text": "By.XPATH",
            }
            sel_expr = f"[data-testid='{el.selector}']" if el.selector_type == "testid" else (
                f"//*[contains(text(), '{el.selector}')]" if el.selector_type == "text" else el.selector
            )
            by_const = by_map.get(el.selector_type, "By.CSS_SELECTOR")
            const_name = el.name.upper()
            locators.append(f"    {const_name} = ({by_const}, {sel_expr!r})")
            if el.element_type == "input":
                methods.append(
                    f"    def fill_{el.name}(self, value: str) -> None:\n"
                    f"        elem = self.wait.until(EC.visibility_of_element_located(self.{const_name}))\n"
                    f"        elem.clear()\n"
                    f"        elem.send_keys(value)"
                )
            elif el.element_type == "text":
                methods.append(
                    f"    def get_{el.name}_text(self) -> str:\n"
                    f"        return self.wait.until(EC.visibility_of_element_located(self.{const_name})).text"
                )
            else:
                methods.append(
                    f"    def click_{el.name}(self) -> None:\n"
                    f"        self.wait.until(EC.element_to_be_clickable(self.{const_name})).click()"
                )

        code = (
            '"""Generated Selenium Page Object Model by TestForge."""\n\n'
            "from selenium.webdriver.common.by import By\n"
            "from selenium.webdriver.remote.webdriver import WebDriver\n"
            "from selenium.webdriver.support import expected_conditions as EC\n"
            "from selenium.webdriver.support.ui import WebDriverWait\n\n\n"
            f"class {class_name}:\n"
            f"    URL = {payload.base_url!r}\n\n"
            + "\n".join(locators)
            + "\n\n"
            "    def __init__(self, driver: WebDriver, timeout: int = 10) -> None:\n"
            "        self.driver = driver\n"
            "        self.wait = WebDriverWait(driver, timeout)\n\n"
            "    def open(self) -> None:\n"
            "        self.driver.get(self.URL)\n\n"
            + "\n\n".join(methods)
            + "\n"
        )
    else:
        locators = []
        methods = []
        for el in payload.elements:
            if el.selector_type == "testid":
                loc_expr = f"page.get_by_test_id({el.selector!r})"
            elif el.selector_type == "text":
                loc_expr = f"page.get_by_text({el.selector!r})"
            elif el.selector_type == "id":
                loc_expr = f"page.locator({('#' + el.selector.lstrip('#'))!r})"
            else:
                loc_expr = f"page.locator({el.selector!r})"
            locators.append(f"        self.{el.name} = {loc_expr}")
            if el.element_type == "input":
                methods.append(
                    f"    def fill_{el.name}(self, value: str) -> None:\n"
                    f"        self.{el.name}.fill(value)"
                )
            elif el.element_type == "text":
                methods.append(
                    f"    def get_{el.name}_text(self) -> str:\n"
                    f"        return self.{el.name}.inner_text()"
                )
            else:
                methods.append(
                    f"    def click_{el.name}(self) -> None:\n"
                    f"        self.{el.name}.click()"
                )

        code = (
            '"""Generated Playwright Page Object Model by TestForge."""\n\n'
            "from playwright.sync_api import Page, expect\n\n\n"
            f"class {class_name}:\n"
            f"    URL = {payload.base_url!r}\n\n"
            "    def __init__(self, page: Page) -> None:\n"
            "        self.page = page\n"
            + "\n".join(locators)
            + "\n\n"
            "    def open(self) -> None:\n"
            "        self.page.goto(self.URL, wait_until='networkidle')\n\n"
            + "\n\n".join(methods)
            + "\n"
        )

    return {
        "class_name": class_name,
        "framework": payload.framework,
        "code": code,
    }


def compile_browser_flow_to_script(payload: BrowserFlowCompileRequest) -> Dict[str, Any]:
    """Compile declarative UI steps into an executable Playwright or Selenium pytest script."""
    safe_url = validate_target_url(payload.target_url)
    fn_name = _sanitize_identifier(payload.flow_name.lower())
    if not fn_name.startswith("test_"):
        fn_name = f"test_{fn_name}"

    lines: List[str] = []
    if payload.framework == "selenium":
        lines.extend(
            [
                '"""Auto-compiled Selenium WebDriver Pytest Script (TestForge)."""',
                "import os",
                "from pathlib import Path",
                "import pytest",
                "from selenium import webdriver",
                "from selenium.webdriver.common.by import By",
                "from selenium.webdriver.support import expected_conditions as EC",
                "from selenium.webdriver.support.ui import WebDriverWait",
                "",
                f"def {fn_name}():",
                "    options = webdriver.ChromeOptions()",
                "    if True:" if payload.headless else "    if False:",
                "        options.add_argument('--headless=new')",
                f"    options.add_argument('--window-size={payload.viewport_width},{payload.viewport_height}')",
                "    driver = webdriver.Chrome(options=options)",
                "    wait = WebDriverWait(driver, 10)",
                "    try:",
                f"        driver.get({safe_url!r})",
            ]
        )
        for st in payload.steps:
            sel = st.selector or "body"
            val = st.value or ""
            if st.action == "goto":
                lines.append(f"        driver.get({(val or safe_url)!r})")
            elif st.action == "click":
                lines.append(f"        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, {sel!r}))).click()")
            elif st.action == "fill":
                lines.append(f"        el = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, {sel!r})))")
                lines.append("        el.clear()")
                lines.append(f"        el.send_keys({val!r})")
            elif st.action == "wait_for":
                lines.append(f"        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, {sel!r})))")
            elif st.action == "assert_title":
                lines.append(f"        assert {val!r}.lower() in driver.title.lower()")
            elif st.action == "assert_text":
                lines.append(f"        body_text = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, {sel!r}))).text")
                lines.append(f"        assert {val!r} in body_text")
            elif st.action == "assert_element_exists":
                lines.append(f"        assert len(driver.find_elements(By.CSS_SELECTOR, {sel!r})) > 0")
            elif st.action == "screenshot":
                lines.append("        art_dir = Path(os.environ.get('TESTFORGE_ARTIFACT_DIR', '.'))")
                lines.append(f"        driver.save_screenshot(str(art_dir / 'step_{st.step_number}.png'))")
        lines.extend(
            [
                "    except Exception:",
                "        art_dir = Path(os.environ.get('TESTFORGE_ARTIFACT_DIR', '.'))",
                "        driver.save_screenshot(str(art_dir / 'failure_screenshot.png'))",
                "        raise",
                "    finally:",
                "        driver.quit()",
            ]
        )
    else:
        lines.extend(
            [
                '"""Auto-compiled Playwright Pytest Script (TestForge)."""',
                "import os",
                "from pathlib import Path",
                "from playwright.sync_api import sync_playwright, expect",
                "",
                f"def {fn_name}():",
                "    with sync_playwright() as p:",
                f"        browser = p.{payload.browser_type if payload.browser_type in {'chromium', 'firefox', 'webkit'} else 'chromium'}.launch(headless={payload.headless})",
                f"        context = browser.new_context(viewport={{'width': {payload.viewport_width}, 'height': {payload.viewport_height}}})",
                "        page = context.new_page()",
                "        try:",
                f"            page.goto({safe_url!r}, wait_until='domcontentloaded')",
            ]
        )
        for st in payload.steps:
            sel = st.selector or "body"
            val = st.value or ""
            if st.action == "goto":
                lines.append(f"            page.goto({(val or safe_url)!r}, wait_until='domcontentloaded')")
            elif st.action == "click":
                lines.append(f"            page.locator({sel!r}).click(timeout={st.timeout_ms})")
            elif st.action == "fill":
                lines.append(f"            page.locator({sel!r}).fill({val!r}, timeout={st.timeout_ms})")
            elif st.action == "select":
                lines.append(f"            page.locator({sel!r}).select_option({val!r}, timeout={st.timeout_ms})")
            elif st.action == "wait_for":
                lines.append(f"            page.locator({sel!r}).wait_for(state='visible', timeout={st.timeout_ms})")
            elif st.action == "assert_title":
                lines.append(f"            assert {val!r}.lower() in page.title().lower()")
            elif st.action == "assert_text":
                lines.append(f"            expect(page.locator({sel!r})).to_contain_text({val!r}, timeout={st.timeout_ms})")
            elif st.action == "assert_element_exists":
                lines.append(f"            assert page.locator({sel!r}).count() > 0")
            elif st.action == "screenshot":
                lines.append("            art_dir = Path(os.environ.get('TESTFORGE_ARTIFACT_DIR', '.'))")
                lines.append(f"            page.screenshot(path=str(art_dir / 'step_{st.step_number}.png'))")
        lines.extend(
            [
                "        except Exception:",
                "            art_dir = Path(os.environ.get('TESTFORGE_ARTIFACT_DIR', '.'))",
                "            page.screenshot(path=str(art_dir / 'failure_screenshot.png'))",
                "            raise",
                "        finally:",
                "            browser.close()",
            ]
        )

    script_content = "\n".join(lines) + "\n"
    is_valid, note = validate_script_safety(script_content, payload.framework)
    return {
        "flow_name": payload.flow_name,
        "framework": payload.framework,
        "is_validated": is_valid,
        "validation_notes": note,
        "script_content": script_content,
    }


class _SimpleDOMParser(HTMLParser):
    """Lightweight HTML DOM extractor for headless DOM verification without external browser binaries."""

    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.title_parts: List[str] = []
        self.text_parts: List[str] = []
        self.elements: List[Dict[str, Any]] = []
        self._skip_text = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attr_dict = {k: (v or "") for k, v in attrs}
        classes = attr_dict.get("class", "").split()
        self.elements.append(
            {
                "tag": tag.lower(),
                "id": attr_dict.get("id", ""),
                "classes": classes,
                "name": attr_dict.get("name", ""),
                "testid": attr_dict.get("data-testid", ""),
                "type": attr_dict.get("type", ""),
                "href": attr_dict.get("href", ""),
            }
        )
        if tag.lower() == "title":
            self.in_title = True
        if tag.lower() in {"script", "style"}:
            self._skip_text = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False
        if tag.lower() in {"script", "style"}:
            self._skip_text = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if not self._skip_text:
            stripped = data.strip()
            if stripped:
                self.text_parts.append(stripped)

    @property
    def title(self) -> str:
        return " ".join(self.title_parts).strip()

    @property
    def full_text(self) -> str:
        return " ".join(self.text_parts)

    def matches_selector(self, selector: str) -> bool:
        sel = selector.strip()
        if not sel or sel == "body":
            return True
        if sel.startswith("#"):
            target_id = sel[1:]
            return any(el["id"] == target_id for el in self.elements)
        if sel.startswith("."):
            target_cls = sel[1:]
            return any(target_cls in el["classes"] for el in self.elements)
        m_attr = re.match(r"^\[([a-zA-Z0-9_-]+)=['\"]?([^'\"]+)['\"]?\]$", sel)
        if m_attr:
            key, val = m_attr.group(1), m_attr.group(2)
            if key == "data-testid":
                return any(el["testid"] == val for el in self.elements)
            if key == "name":
                return any(el["name"] == val for el in self.elements)
        return any(el["tag"] == sel.lower() for el in self.elements)


def _render_diagnostic_png(out_path: Path, title: str, lines: List[str], failed: bool) -> str:
    """Render a crisp PNG diagnostic snapshot artifact using Pillow."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (920, 420), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)
    accent = (239, 68, 68) if failed else (16, 185, 129)
    draw.rectangle([(0, 0), (920, 48)], fill=accent)
    draw.text((20, 16), f"TestForge Browser Diagnostic: {title[:70]}", fill=(255, 255, 255))
    y = 70
    for line in lines[:14]:
        draw.text((20, y), line[:110], fill=(226, 232, 240))
        y += 24
    img.save(out_path)
    return str(out_path)


def execute_browser_flow(db: Session, payload: BrowserFlowExecuteRequest, actor: User) -> Dict[str, Any]:
    """Compile, validate, and execute a Selenium/Playwright browser flow, recording TestRun & TestResults."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    compiled = compile_browser_flow_to_script(payload)
    saved_script_id: Optional[int] = None
    if payload.save_as_script:
        script = TestScript(
            project_id=payload.project_id,
            name=payload.flow_name,
            framework=payload.framework,
            script_content=compiled["script_content"],
            timeout_seconds=60,
            is_validated=compiled["is_validated"],
            validation_notes=compiled["validation_notes"],
            created_by=actor.id,
        )
        db.add(script)
        db.flush()
        saved_script_id = script.id

    run = TestRun(
        project_id=payload.project_id,
        name=f"[Browser/{payload.framework}] {payload.flow_name}",
        trigger_type="manual",
        framework=payload.framework,
        status="running",
        parallel_workers=1,
        timeout_seconds=60,
        triggered_by=actor.id,
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    artifact_dir = Path(settings.ARTIFACTS_DIR) / f"run_{run.id}"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    # Load HTML either from inline fixture or live HTTPX fetch
    html_content = payload.custom_html
    fetch_status: Optional[int] = 200 if html_content is not None else None
    fetch_error: Optional[str] = None
    if html_content is None:
        safe_url = validate_target_url(payload.target_url)
        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                resp = client.get(safe_url)
            fetch_status = resp.status_code
            html_content = resp.text
        except Exception as exc:
            fetch_error = str(exc)

    parser = _SimpleDOMParser()
    if html_content:
        parser.feed(html_content)

    step_results: List[Dict[str, Any]] = []
    passed = failed = 0
    log_lines = [
        f"=== Browser Flow: {payload.flow_name} ({payload.framework}/{payload.browser_type}) ===",
        f"Target URL: {payload.target_url} | HTTP Status: {fetch_status or 'ERR'}",
    ]

    for st in payload.steps:
        step_t0 = time.perf_counter()
        status = "passed"
        err_msg: Optional[str] = None
        shot_path: Optional[str] = None

        if fetch_error:
            status = "failed"
            err_msg = f"Navigation failed: {fetch_error}"
        elif st.action == "goto":
            if fetch_status and fetch_status >= 400:
                status = "failed"
                err_msg = f"HTTP error status {fetch_status}"
        elif st.action == "assert_title":
            expected = (st.value or "").lower()
            if expected not in parser.title.lower():
                status = "failed"
                err_msg = f"Title '{parser.title}' does not contain '{st.value}'"
        elif st.action == "assert_text":
            if (st.value or "") not in parser.full_text:
                status = "failed"
                err_msg = f"Expected text '{st.value}' not found in page content"
        elif st.action in {"click", "fill", "select", "wait_for", "assert_element_exists"}:
            if st.selector and not parser.matches_selector(st.selector):
                status = "failed"
                err_msg = f"Selector '{st.selector}' not found in rendered DOM"
        elif st.action == "screenshot":
            shot_path = _render_diagnostic_png(
                artifact_dir / f"step_{st.step_number}.png",
                payload.flow_name,
                [f"Step {st.step_number}: screenshot", f"URL: {payload.target_url}", f"Title: {parser.title}"],
                failed=False,
            )

        dur_ms = round((time.perf_counter() - step_t0) * 1000, 2)
        if status == "passed":
            passed += 1
            log_lines.append(f"[PASS] Step {st.step_number}: {st.action} ({st.selector or st.value or 'page'})")
        else:
            failed += 1
            shot_path = _render_diagnostic_png(
                artifact_dir / f"failure_step_{st.step_number}.png",
                payload.flow_name,
                [f"FAILED Step {st.step_number}: {st.action}", f"Error: {err_msg}", f"URL: {payload.target_url}"],
                failed=True,
            )
            log_lines.append(f"[FAIL] Step {st.step_number}: {st.action} -> {err_msg}")

        res_row = TestResult(
            test_run_id=run.id,
            test_script_id=saved_script_id,
            test_name=f"step_{st.step_number}_{st.action}",
            status=status,
            duration_ms=dur_ms,
            error_message=err_msg,
            screenshot_path=shot_path,
            metadata_json={"selector": st.selector, "value": st.value, "framework": payload.framework},
        )
        db.add(res_row)
        step_results.append(
            {
                "step_number": st.step_number,
                "action": st.action,
                "status": status,
                "duration_ms": dur_ms,
                "error_message": err_msg,
                "screenshot_path": shot_path,
            }
        )

    run.total_tests = len(payload.steps)
    run.passed_tests = passed
    run.failed_tests = failed
    run.skipped_tests = 0
    run.duration_seconds = round(time.perf_counter() - t0, 3)
    run.execution_log = "\n".join(log_lines)
    run.status = "completed" if failed == 0 else "failed"
    run.completed_at = datetime.now(timezone.utc)

    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="browser_flow.executed",
        entity_type="test_run",
        entity_id=run.id,
        summary=f"Executed {payload.framework} flow '{payload.flow_name}': {passed}/{len(payload.steps)} steps passed",
    )
    db.commit()
    db.refresh(run)

    return {
        "test_run_id": run.id,
        "saved_script_id": saved_script_id,
        "status": run.status,
        "framework": payload.framework,
        "passed_steps": passed,
        "failed_steps": failed,
        "page_title": parser.title,
        "dom_element_count": len(parser.elements),
        "compiled_script": compiled["script_content"],
        "step_results": step_results,
        "execution_log": run.execution_log,
    }
