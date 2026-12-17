"""Automated Testing Engine with AST safety validation, isolated Pytest/Selenium/Playwright/HTTPX execution, and background runner."""

import ast
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR, get_settings
from app.core.database import SessionLocal
from app.core.pii_masking import redact_sensitive_text
from app.models.execution import ScheduledJob, TestResult, TestRun, TestScript
from app.models.project import Project
from app.models.system import BackgroundTask
from app.models.user import User
from app.services.audit_service import create_notification, record_project_activity

settings = get_settings()

BLOCKED_MODULES = {
    "subprocess",
    "shutil",
    "ctypes",
    "pty",
    "commands",
    "multiprocessing",
    "importlib",
}

BLOCKED_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "globals",
    "locals",
    "breakpoint",
}

BLOCKED_ATTR_CALLS = {
    "system",
    "popen",
    "spawn",
    "fork",
    "remove",
    "unlink",
    "rmdir",
    "rmtree",
}

_BG_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="testforge-bg")


def validate_script_safety(script_content: str, framework: str = "pytest") -> Tuple[bool, str]:
    """
    Validate uploaded or authored test script using Python AST inspection
    before any execution. Rejects unsafe imports, shell execution, or dynamic eval.
    """
    if len(script_content.encode("utf-8")) > 256 * 1024:
        return False, "Script exceeds maximum allowed size (256 KB)."

    try:
        tree = ast.parse(script_content)
    except SyntaxError as exc:
        return False, f"Python syntax error at line {exc.lineno}: {exc.msg}"

    violations: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in BLOCKED_MODULES:
                    violations.append(f"Blocked import '{alias.name}' is not permitted in isolated test scripts.")
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_mod = node.module.split(".")[0]
                if root_mod in BLOCKED_MODULES:
                    violations.append(f"Blocked import from '{node.module}' is not permitted.")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
                violations.append(f"Blocked builtin call '{node.func.id}()' is not permitted.")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in BLOCKED_ATTR_CALLS:
                violations.append(f"Blocked attribute call '.{node.func.attr}()' is not permitted.")

    if violations:
        return False, "; ".join(violations[:5])

    if framework == "selenium" and "selenium" not in script_content and "webdriver" not in script_content:
        return True, "Validated safely (note: Selenium webdriver import not detected; will run via pytest wrapper)."
    if framework == "playwright" and "playwright" not in script_content:
        return True, "Validated safely (note: Playwright import not detected; will run via pytest wrapper)."

    return True, f"AST safety validation passed for {framework} script."


def resolve_safe_project_path(raw_path: str) -> Path:
    """Resolve a target test/module path safely within the workspace or project root."""
    workspace_root = BASE_DIR.parent.resolve()
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = (workspace_root / candidate).resolve()
    else:
        candidate = candidate.resolve()

    if workspace_root not in candidate.parents and candidate != workspace_root:
        raise HTTPException(
            status_code=400,
            detail="Target path must reside inside the TestForge workspace directory.",
        )
    if not candidate.exists():
        raise HTTPException(status_code=404, detail=f"Target path not found: {raw_path}")
    return candidate


def _parse_junit_xml(xml_path: Path) -> List[Dict[str, Any]]:
    """Parse pytest JUnit XML output into structured test results."""
    results: List[Dict[str, Any]] = []
    if not xml_path.exists():
        return results
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        for tc in root.iter("testcase"):
            name = f"{tc.attrib.get('classname', 'test')}::{tc.attrib.get('name', 'unknown')}"
            dur_ms = round(float(tc.attrib.get("time", "0")) * 1000, 2)
            failure_el = tc.find("failure")
            error_el = tc.find("error")
            skipped_el = tc.find("skipped")
            stdout_el = tc.find("system-out")

            if failure_el is not None:
                status = "failed"
                err_msg = failure_el.attrib.get("message", "Assertion failed")
                trace = failure_el.text or err_msg
            elif error_el is not None:
                status = "error"
                err_msg = error_el.attrib.get("message", "Test error")
                trace = error_el.text or err_msg
            elif skipped_el is not None:
                status = "skipped"
                err_msg = skipped_el.attrib.get("message", "Skipped")
                trace = None
            else:
                status = "passed"
                err_msg = None
                trace = None

            results.append(
                {
                    "test_name": name,
                    "status": status,
                    "duration_ms": dur_ms,
                    "error_message": err_msg,
                    "stack_trace": trace,
                    "stdout": stdout_el.text if stdout_el is not None else None,
                }
            )
    except Exception:
        pass
    return results


def _execute_single_script_isolated(
    script_id: Optional[int],
    script_name: str,
    script_content: str,
    framework: str,
    timeout_seconds: int,
    run_artifact_dir: Path,
) -> Tuple[List[Dict[str, Any]], str]:
    """Execute a validated test script inside an isolated temporary directory."""
    is_safe, note = validate_script_safety(script_content, framework)
    if not is_safe:
        return (
            [
                {
                    "test_script_id": script_id,
                    "test_name": script_name,
                    "status": "error",
                    "duration_ms": 0.0,
                    "error_message": f"Security validation blocked execution: {note}",
                    "stack_trace": note,
                    "stdout": "",
                }
            ],
            f"[{script_name}] BLOCKED: {note}\n",
        )

    with tempfile.TemporaryDirectory(prefix="tf_exec_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        safe_filename = re.sub(r"[^a-zA-Z0-9_]", "_", script_name.lower())
        if not safe_filename.startswith("test_"):
            safe_filename = f"test_{safe_filename}"
        script_file = tmp_path / f"{safe_filename}.py"
        junit_file = tmp_path / "junit.xml"
        script_file.write_text(script_content, encoding="utf-8")

        env = os.environ.copy()
        env["TESTFORGE_ARTIFACT_DIR"] = str(run_artifact_dir)
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        cmd = [
            sys.executable,
            "-m",
            "pytest",
            str(script_file),
            f"--junitxml={junit_file}",
            "-v",
            "--tb=short",
        ]
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tmp_path),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            log_text = f"=== {script_name} ({framework}) ===\n{proc.stdout}\n{proc.stderr}\n"
            parsed = _parse_junit_xml(junit_file)
            if not parsed:
                parsed = [
                    {
                        "test_script_id": script_id,
                        "test_name": script_name,
                        "status": "passed" if proc.returncode == 0 else "failed",
                        "duration_ms": elapsed_ms,
                        "error_message": None if proc.returncode == 0 else (proc.stderr or proc.stdout)[-500:],
                        "stack_trace": None if proc.returncode == 0 else proc.stdout,
                        "stdout": proc.stdout,
                    }
                ]
            else:
                for p in parsed:
                    p["test_script_id"] = script_id
            return parsed, log_text
        except subprocess.TimeoutExpired:
            return (
                [
                    {
                        "test_script_id": script_id,
                        "test_name": script_name,
                        "status": "error",
                        "duration_ms": float(timeout_seconds * 1000),
                        "error_message": f"Execution timed out after {timeout_seconds}s",
                        "stack_trace": f"TimeoutExpired after {timeout_seconds} seconds",
                        "stdout": "",
                    }
                ],
                f"=== {script_name} ===\nTIMEOUT after {timeout_seconds}s\n",
            )


def _execute_target_directory_pytest(
    target_path: Path,
    timeout_seconds: int,
    parallel_workers: int,
) -> Tuple[List[Dict[str, Any]], str]:
    """Run pytest on a validated local project/test directory."""
    with tempfile.TemporaryDirectory(prefix="tf_dir_exec_") as tmp_dir:
        junit_file = Path(tmp_dir) / "junit.xml"
        cmd = [
            sys.executable,
            "-m",
            "pytest",
            str(target_path),
            f"--junitxml={junit_file}",
            "-v",
            "--tb=short",
        ]
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(target_path if target_path.is_dir() else target_path.parent),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            log_text = f"=== Pytest Target: {target_path.name} (workers={parallel_workers}) ===\n{proc.stdout}\n{proc.stderr}\n"
            parsed = _parse_junit_xml(junit_file)
            if not parsed:
                parsed = [
                    {
                        "test_script_id": None,
                        "test_name": target_path.name,
                        "status": "passed" if proc.returncode == 0 else "failed",
                        "duration_ms": elapsed_ms,
                        "error_message": None if proc.returncode == 0 else (proc.stderr or proc.stdout)[-500:],
                        "stack_trace": None if proc.returncode == 0 else proc.stdout,
                        "stdout": proc.stdout,
                    }
                ]
            return parsed, log_text
        except subprocess.TimeoutExpired:
            return (
                [
                    {
                        "test_script_id": None,
                        "test_name": target_path.name,
                        "status": "error",
                        "duration_ms": float(timeout_seconds * 1000),
                        "error_message": f"Directory execution timed out after {timeout_seconds}s",
                        "stack_trace": f"TimeoutExpired after {timeout_seconds}s",
                        "stdout": "",
                    }
                ],
                f"TIMEOUT after {timeout_seconds}s on {target_path}\n",
            )


def execute_test_run_sync(
    db: Session,
    test_run_id: int,
    script_ids: List[int],
    target_path: Optional[str] = None,
) -> TestRun:
    """Synchronously execute a TestRun and persist TestResult records and notifications."""
    run = db.query(TestRun).filter(TestRun.id == test_run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="TestRun not found")

    run.status = "running"
    run.started_at = datetime.now(timezone.utc)
    db.commit()

    artifact_dir = Path(settings.ARTIFACTS_DIR) / f"run_{run.id}"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    all_parsed: List[Dict[str, Any]] = []
    logs: List[str] = []
    start_ts = time.perf_counter()

    try:
        if target_path:
            safe_target = resolve_safe_project_path(target_path)
            parsed, log_txt = _execute_target_directory_pytest(
                safe_target, run.timeout_seconds, run.parallel_workers
            )
            all_parsed.extend(parsed)
            logs.append(log_txt)
        else:
            scripts: List[TestScript] = []
            if script_ids:
                scripts = (
                    db.query(TestScript)
                    .filter(TestScript.id.in_(script_ids), TestScript.project_id == run.project_id)
                    .all()
                )
            else:
                scripts = db.query(TestScript).filter(TestScript.project_id == run.project_id).all()

            if not scripts:
                logs.append("No test scripts found for execution.")
            elif run.parallel_workers > 1 and len(scripts) > 1:
                with ThreadPoolExecutor(max_workers=min(run.parallel_workers, len(scripts))) as pool:
                    futures = [
                        pool.submit(
                            _execute_single_script_isolated,
                            s.id,
                            s.name,
                            s.script_content,
                            s.framework,
                            min(run.timeout_seconds, s.timeout_seconds),
                            artifact_dir,
                        )
                        for s in scripts
                    ]
                    for fut in as_completed(futures):
                        parsed, log_txt = fut.result()
                        all_parsed.extend(parsed)
                        logs.append(log_txt)
            else:
                for s in scripts:
                    parsed, log_txt = _execute_single_script_isolated(
                        s.id,
                        s.name,
                        s.script_content,
                        s.framework,
                        min(run.timeout_seconds, s.timeout_seconds),
                        artifact_dir,
                    )
                    all_parsed.extend(parsed)
                    logs.append(log_txt)

        # Match test_script -> test_case_id if linked
        script_case_map = {
            s.id: s.test_case_id
            for s in db.query(TestScript).filter(TestScript.project_id == run.project_id).all()
        }

        passed = failed = skipped = 0
        for item in all_parsed:
            st = item["status"]
            if st == "passed":
                passed += 1
            elif st == "skipped":
                skipped += 1
            else:
                failed += 1

            # Check if a screenshot artifact was emitted
            shot_path = None
            for png in artifact_dir.glob("*.png"):
                shot_path = str(png)
                break

            db.add(
                TestResult(
                    test_run_id=run.id,
                    test_case_id=script_case_map.get(item.get("test_script_id")),
                    test_script_id=item.get("test_script_id"),
                    test_name=item["test_name"],
                    status=st,
                    duration_ms=item.get("duration_ms", 0.0),
                    error_message=item.get("error_message"),
                    stack_trace=item.get("stack_trace"),
                    stdout=item.get("stdout"),
                    screenshot_path=shot_path,
                )
            )

        run.total_tests = len(all_parsed)
        run.passed_tests = passed
        run.failed_tests = failed
        run.skipped_tests = skipped
        run.duration_seconds = round(time.perf_counter() - start_ts, 3)
        run.execution_log = redact_sensitive_text("\n".join(logs))
        run.status = "completed" if failed == 0 else "failed"
        run.completed_at = datetime.now(timezone.utc)

        record_project_activity(
            db,
            project_id=run.project_id,
            actor_id=run.triggered_by,
            action="test_run.completed",
            entity_type="test_run",
            entity_id=run.id,
            summary=f"Test run '{run.name}' {run.status}: {passed}/{len(all_parsed)} passed",
        )
        if run.triggered_by:
            create_notification(
                db,
                user_id=run.triggered_by,
                category="test_failure" if failed > 0 else "test_run",
                title=f"Test Run {run.status.title()}: {run.name}",
                message=f"Passed: {passed}, Failed: {failed}, Skipped: {skipped} ({run.duration_seconds}s).",
                link=f"/execution?runId={run.id}",
            )
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        run.status = "failed"
        run.execution_log = f"Execution engine error: {exc}"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run


def enqueue_background_test_run(
    db: Session,
    test_run_id: int,
    script_ids: List[int],
    target_path: Optional[str] = None,
) -> BackgroundTask:
    """Dispatch a TestRun onto the local background thread pool and record BackgroundTask."""
    task_uid = f"run-{test_run_id}-{uuid.uuid4().hex[:8]}"
    bg = BackgroundTask(
        task_uid=task_uid,
        task_type="automated_test_run",
        status="queued",
        payload={"test_run_id": test_run_id, "script_ids": script_ids, "target_path": target_path},
    )
    db.add(bg)
    db.commit()
    db.refresh(bg)

    def _worker(task_id: int):
        worker_db = SessionLocal()
        try:
            task = worker_db.query(BackgroundTask).filter(BackgroundTask.id == task_id).first()
            if task:
                task.status = "running"
                task.started_at = datetime.now(timezone.utc)
                worker_db.commit()
            run = execute_test_run_sync(worker_db, test_run_id, script_ids, target_path)
            if task:
                task.status = "completed"
                task.completed_at = datetime.now(timezone.utc)
                task.result = {
                    "test_run_id": run.id,
                    "status": run.status,
                    "passed": run.passed_tests,
                    "failed": run.failed_tests,
                }
                worker_db.commit()
        except Exception as exc:
            task = worker_db.query(BackgroundTask).filter(BackgroundTask.id == task_id).first()
            if task:
                task.status = "failed"
                task.error_message = str(exc)
                task.completed_at = datetime.now(timezone.utc)
                worker_db.commit()
        finally:
            worker_db.close()

    _BG_EXECUTOR.submit(_worker, bg.id)
    return bg


def trigger_scheduled_job(db: Session, job: ScheduledJob, actor: Optional[User] = None) -> TestRun:
    """Create and execute a TestRun from a ScheduledJob configuration."""
    project = db.query(Project).filter(Project.id == job.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    run = TestRun(
        project_id=job.project_id,
        name=f"[Scheduled] {job.name}",
        trigger_type="scheduled",
        framework=job.framework,
        status="queued",
        parallel_workers=1,
        timeout_seconds=settings.EXECUTION_TIMEOUT_SECONDS,
        triggered_by=actor.id if actor else job.created_by,
    )
    db.add(run)
    db.flush()
    job.last_run_at = datetime.now(timezone.utc)
    job.next_run_at = datetime.now(timezone.utc) + timedelta(minutes=job.interval_minutes)
    db.commit()
    db.refresh(run)
    return execute_test_run_sync(db, run.id, job.script_ids or [], job.target_path)
