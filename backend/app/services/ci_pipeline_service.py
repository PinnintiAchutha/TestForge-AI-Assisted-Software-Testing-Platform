"""CI/CD Webhook management, GitHub Actions workflow generator, retry-aware pipeline triggers, and flaky quarantine."""

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.ai.bug_analyzer import detect_flaky_tests
from app.models.ci_automation import CIPipelineBuild, FlakyQuarantine, WebhookEndpoint
from app.models.execution import TestResult, TestRun
from app.models.project import Project
from app.models.user import User
from app.schemas.ci_automation import (
    CIPipelineTriggerRequest,
    FlakyQuarantineCreate,
    FlakyQuarantineUpdate,
    WebhookCreate,
)
from app.services.audit_service import record_audit_log, record_project_activity
from app.services.browser_automation import validate_target_url
from app.services.execution_engine import execute_test_run_sync


def compute_hmac_signature(secret: str, payload_bytes: bytes) -> str:
    """Compute GitHub-compatible sha256 HMAC signature."""
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_hmac_signature(secret: str, payload_bytes: bytes, signature_header: Optional[str]) -> bool:
    if not signature_header:
        return False
    expected = compute_hmac_signature(secret, payload_bytes)
    return hmac.compare_digest(expected, signature_header.strip())


def create_webhook(db: Session, payload: WebhookCreate, actor: User) -> WebhookEndpoint:
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    safe_url = validate_target_url(payload.target_url)
    secret = payload.secret_token or secrets.token_hex(24)
    wh = WebhookEndpoint(
        project_id=payload.project_id,
        name=payload.name,
        provider=payload.provider,
        target_url=safe_url,
        secret_token=secret,
        events=payload.events,
        is_active=payload.is_active,
        created_by=actor.id,
    )
    db.add(wh)
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="webhook.create",
        resource_type="webhook_endpoint",
        details={"project_id": payload.project_id, "provider": payload.provider},
    )
    db.commit()
    db.refresh(wh)
    return wh


def dispatch_webhook_event(
    db: Session,
    project_id: int,
    event_name: str,
    event_payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Sign and dispatch an event to active subscribed webhooks (non-fatal on unreachable targets)."""
    hooks = (
        db.query(WebhookEndpoint)
        .filter(WebhookEndpoint.project_id == project_id, WebhookEndpoint.is_active.is_(True))
        .all()
    )
    deliveries: List[Dict[str, Any]] = []
    body_bytes = json.dumps({"event": event_name, "project_id": project_id, "data": event_payload}).encode("utf-8")

    for hook in hooks:
        if hook.events and event_name not in hook.events:
            continue
        sig = compute_hmac_signature(hook.secret_token, body_bytes)
        status_code: Optional[int] = None
        delivered = False
        err: Optional[str] = None
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.post(
                    hook.target_url,
                    content=body_bytes,
                    headers={"Content-Type": "application/json", "X-TestForge-Signature": sig},
                )
            status_code = r.status_code
            delivered = 200 <= r.status_code < 300
        except Exception as exc:
            err = str(exc)

        hook.trigger_count += 1
        hook.last_triggered_at = datetime.now(timezone.utc)
        deliveries.append(
            {"webhook_id": hook.id, "name": hook.name, "delivered": delivered, "status_code": status_code, "error": err}
        )
    db.commit()
    return deliveries


def generate_github_actions_yaml(project: Project, testforge_url: str = "http://localhost:8000") -> str:
    """Generate a ready-to-use GitHub Actions workflow YAML integrating with TestForge CI webhooks."""
    return (
        f"name: TestForge QA Pipeline ({project.key})\n\n"
        "on:\n"
        "  push:\n"
        "    branches: [ main, develop ]\n"
        "  pull_request:\n"
        "    branches: [ main ]\n\n"
        "jobs:\n"
        "  testforge-verification:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n"
        "        with:\n"
        "          python-version: '3.12'\n"
        "      - name: Run Local Pytest & Coverage\n"
        "        run: |\n"
        "          pip install pytest coverage\n"
        "          coverage run -m pytest -v\n"
        "          coverage report\n"
        "      - name: Trigger TestForge CI Verification\n"
        "        if: always()\n"
        "        run: |\n"
        f"          curl -s -X POST \"{testforge_url}/api/v1/ci/pipelines/trigger\" \\\n"
        "            -H \"Content-Type: application/json\" \\\n"
        "            -H \"Authorization: Bearer ${{ secrets.TESTFORGE_JWT }}\" \\\n"
        f"            -d '{{\"project_id\": {project.id}, \"provider\": \"github_actions\", \"branch\": \"${{{{ github.ref_name }}}}\", \"commit_sha\": \"${{{{ github.sha }}}}\", \"event_type\": \"${{{{ github.event_name }}}}\", \"retry_limit\": 1}}'\n"
    )


def trigger_ci_pipeline(
    db: Session,
    payload: CIPipelineTriggerRequest,
    actor: Optional[User] = None,
    webhook_id: Optional[int] = None,
) -> CIPipelineBuild:
    """Execute a CI/CD pipeline build with retry policy for transient failures and quarantined flaky handling."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    quarantined_names = {
        q.test_name
        for q in db.query(FlakyQuarantine)
        .filter(FlakyQuarantine.project_id == payload.project_id, FlakyQuarantine.status == "quarantined")
        .all()
    }

    build = CIPipelineBuild(
        project_id=payload.project_id,
        provider=payload.provider,
        branch=payload.branch,
        commit_sha=payload.commit_sha,
        commit_message=payload.commit_message,
        event_type=payload.event_type,
        status="running",
        triggered_by_webhook_id=webhook_id,
        started_at=datetime.now(timezone.utc),
    )
    db.add(build)
    db.flush()

    attempts = 0
    final_run: Optional[TestRun] = None
    non_quarantined_failures = 0

    for attempt in range(payload.retry_limit + 1):
        attempts = attempt + 1
        run = TestRun(
            project_id=payload.project_id,
            name=f"[CI/{payload.branch}] {payload.commit_sha[:8]} (try {attempts})",
            trigger_type="ci",
            framework="pytest",
            status="queued",
            parallel_workers=1,
            timeout_seconds=60,
            triggered_by=actor.id if actor else None,
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        final_run = execute_test_run_sync(db, run.id, payload.script_ids, payload.target_path)
        non_quarantined_failures = sum(
            1
            for r in final_run.results
            if r.status in {"failed", "error"} and r.test_name not in quarantined_names
        )
        if non_quarantined_failures == 0:
            break

    build.test_run_id = final_run.id if final_run else None
    build.retry_attempts_used = max(0, attempts - 1)
    build.status = "passed" if non_quarantined_failures == 0 else "failed"
    build.completed_at = datetime.now(timezone.utc)
    build.metadata_json = {
        "quarantined_tests_ignored": len(quarantined_names),
        "total_tests": final_run.total_tests if final_run else 0,
        "passed_tests": final_run.passed_tests if final_run else 0,
        "failed_tests": final_run.failed_tests if final_run else 0,
    }

    record_project_activity(
        db,
        project_id=payload.project_id,
        actor_id=actor.id if actor else None,
        action="ci_build.completed",
        entity_type="ci_pipeline_build",
        entity_id=build.id,
        summary=f"CI build #{build.id} ({payload.branch}) {build.status} after {attempts} attempt(s)",
    )
    db.commit()
    db.refresh(build)
    return build


def sync_flaky_quarantine(db: Session, project_id: int, actor: Optional[User] = None) -> List[FlakyQuarantine]:
    """Auto-detect flaky tests from historical runs and register/update them in FlakyQuarantine."""
    runs = db.query(TestRun).filter(TestRun.project_id == project_id).order_by(TestRun.created_at.asc()).all()
    run_ids = [r.id for r in runs]
    rows = (
        db.query(TestResult)
        .filter(TestResult.test_run_id.in_(run_ids))
        .order_by(TestResult.created_at.asc())
        .all()
        if run_ids
        else []
    )
    hist = [{"test_name": r.test_name, "status": r.status} for r in rows]
    flaky = detect_flaky_tests(hist)

    synced: List[FlakyQuarantine] = []
    for item in flaky:
        existing = (
            db.query(FlakyQuarantine)
            .filter(FlakyQuarantine.project_id == project_id, FlakyQuarantine.test_name == item["test_name"])
            .first()
        )
        if existing:
            existing.flakiness_score = item["flakiness_score"]
            existing.fail_count = item["failures"]
            existing.pass_count = item["passes"]
            synced.append(existing)
        else:
            q = FlakyQuarantine(
                project_id=project_id,
                test_name=item["test_name"],
                flakiness_score=item["flakiness_score"],
                fail_count=item["failures"],
                pass_count=item["passes"],
                retry_limit=2,
                auto_retry_enabled=True,
                status="quarantined",
                reason=item["recommendation"],
                quarantined_by=actor.id if actor else None,
            )
            db.add(q)
            synced.append(q)

    db.commit()
    for s in synced:
        db.refresh(s)
    return synced


def upsert_quarantine(db: Session, payload: FlakyQuarantineCreate, actor: User) -> FlakyQuarantine:
    existing = (
        db.query(FlakyQuarantine)
        .filter(FlakyQuarantine.project_id == payload.project_id, FlakyQuarantine.test_name == payload.test_name)
        .first()
    )
    if existing:
        existing.retry_limit = payload.retry_limit
        existing.auto_retry_enabled = payload.auto_retry_enabled
        existing.status = payload.status
        existing.reason = payload.reason
        q = existing
    else:
        q = FlakyQuarantine(
            project_id=payload.project_id,
            test_name=payload.test_name,
            retry_limit=payload.retry_limit,
            auto_retry_enabled=payload.auto_retry_enabled,
            status=payload.status,
            reason=payload.reason,
            quarantined_by=actor.id,
        )
        db.add(q)
    db.commit()
    db.refresh(q)
    return q


def update_quarantine(db: Session, q_id: int, payload: FlakyQuarantineUpdate) -> FlakyQuarantine:
    q = db.query(FlakyQuarantine).filter(FlakyQuarantine.id == q_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quarantine record not found")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(q, k, v)
    db.commit()
    db.refresh(q)
    return q
