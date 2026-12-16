"""CI/CD Webhook, GitHub Actions, Pipeline Build, and Flaky Quarantine routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.ci_automation import CIPipelineBuild, FlakyQuarantine, WebhookEndpoint
from app.models.project import Project
from app.models.user import User
from app.schemas.ci_automation import (
    CIPipelineBuildOut,
    CIPipelineTriggerRequest,
    FlakyQuarantineCreate,
    FlakyQuarantineOut,
    FlakyQuarantineUpdate,
    WebhookCreate,
    WebhookOut,
)
from app.services import ci_pipeline_service

router = APIRouter(prefix="/ci", tags=["Webhooks & CI/CD Pipeline Automation"])


@router.get("/webhooks", response_model=List[WebhookOut])
def list_webhooks(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(WebhookEndpoint)
    if project_id:
        q = q.filter(WebhookEndpoint.project_id == project_id)
    return q.order_by(WebhookEndpoint.created_at.desc()).all()


@router.post("/webhooks", response_model=WebhookOut, status_code=201)
def create_webhook(
    payload: WebhookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    return ci_pipeline_service.create_webhook(db, payload, current_user)


@router.delete("/webhooks/{webhook_id}")
def delete_webhook(
    webhook_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    wh = db.query(WebhookEndpoint).filter(WebhookEndpoint.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    db.delete(wh)
    db.commit()
    return {"message": "Webhook deleted"}


@router.post("/webhooks/{webhook_id}/test-dispatch")
def test_dispatch_webhook(
    webhook_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    wh = db.query(WebhookEndpoint).filter(WebhookEndpoint.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    deliveries = ci_pipeline_service.dispatch_webhook_event(
        db, wh.project_id, "test_run.completed", {"status": "completed", "triggered_by": current_user.username}
    )
    return {"deliveries": deliveries}


@router.post("/webhooks/ingest/{webhook_id}", response_model=CIPipelineBuildOut)
async def ingest_ci_webhook_event(
    webhook_id: int,
    request: Request,
    x_hub_signature_256: Optional[str] = Header(default=None),
    x_github_event: str = Header(default="push"),
    db: Session = Depends(get_db),
):
    """Receive HMAC-signed GitHub/GitLab webhook payload and trigger CI pipeline execution."""
    wh = db.query(WebhookEndpoint).filter(WebhookEndpoint.id == webhook_id, WebhookEndpoint.is_active.is_(True)).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Active webhook endpoint not found")

    raw_body = await request.body()
    if not ci_pipeline_service.verify_hmac_signature(wh.secret_token, raw_body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid HMAC webhook signature")

    body_json = await request.json()
    ref = str(body_json.get("ref", "refs/heads/main"))
    branch = ref.split("/")[-1]
    sha = str(body_json.get("after") or body_json.get("commit_sha") or "HEAD")
    msg = body_json.get("head_commit", {}).get("message") if isinstance(body_json.get("head_commit"), dict) else None

    return ci_pipeline_service.trigger_ci_pipeline(
        db,
        CIPipelineTriggerRequest(
            project_id=wh.project_id,
            provider=wh.provider,
            branch=branch,
            commit_sha=sha,
            commit_message=msg,
            event_type=x_github_event,
            retry_limit=1,
        ),
        webhook_id=wh.id,
    )


@router.get("/github-actions/{project_id}")
def get_github_actions_template(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {
        "project_key": project.key,
        "filename": ".github/workflows/testforge-qa.yml",
        "yaml": ci_pipeline_service.generate_github_actions_yaml(project),
    }


@router.get("/pipelines", response_model=List[CIPipelineBuildOut])
def list_pipeline_builds(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(CIPipelineBuild)
    if project_id:
        q = q.filter(CIPipelineBuild.project_id == project_id)
    return q.order_by(CIPipelineBuild.created_at.desc()).limit(40).all()


@router.post("/pipelines/trigger", response_model=CIPipelineBuildOut, status_code=201)
def trigger_pipeline(
    payload: CIPipelineTriggerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return ci_pipeline_service.trigger_ci_pipeline(db, payload, actor=current_user)


@router.get("/quarantine", response_model=List[FlakyQuarantineOut])
def list_quarantined_tests(
    project_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(FlakyQuarantine)
    if project_id:
        q = q.filter(FlakyQuarantine.project_id == project_id)
    if status:
        q = q.filter(FlakyQuarantine.status == status)
    return q.order_by(FlakyQuarantine.flakiness_score.desc()).all()


@router.post("/quarantine/sync/{project_id}", response_model=List[FlakyQuarantineOut])
def sync_quarantine(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return ci_pipeline_service.sync_flaky_quarantine(db, project_id, actor=current_user)


@router.post("/quarantine", response_model=FlakyQuarantineOut, status_code=201)
def create_or_update_quarantine(
    payload: FlakyQuarantineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return ci_pipeline_service.upsert_quarantine(db, payload, current_user)


@router.patch("/quarantine/{q_id}", response_model=FlakyQuarantineOut)
def update_quarantine_entry(
    q_id: int,
    payload: FlakyQuarantineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return ci_pipeline_service.update_quarantine(db, q_id, payload)
