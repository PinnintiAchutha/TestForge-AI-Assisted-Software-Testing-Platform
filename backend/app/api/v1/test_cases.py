"""Requirements, Test Cases, Versioning, CSV/JSON Import-Export, and Test Suites routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.ai.test_generator import classify_requirement, extract_keywords
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.test_management import Requirement, TestCase, TestCaseVersion, TestSuite
from app.models.user import User
from app.schemas.test_management import (
    RequirementCreate,
    RequirementOut,
    RequirementUpdate,
    TestCaseCreate,
    TestCaseOut,
    TestCaseUpdate,
    TestCaseVersionOut,
    TestSuiteCreate,
    TestSuiteOut,
    TestSuiteUpdate,
)
from app.services import suite_analytics_service, test_case_clone_service, test_case_service

router = APIRouter(tags=["Test Management"])


# --- Requirements ---
@router.get("/requirements", response_model=List[RequirementOut])
def list_requirements(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Requirement)
    if project_id:
        q = q.filter(Requirement.project_id == project_id)
    return q.order_by(Requirement.created_at.desc()).all()


@router.post("/requirements", response_model=RequirementOut, status_code=201)
def create_requirement(
    payload: RequirementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    keywords = extract_keywords(payload.description, top_k=8)
    detected_cat, _ = classify_requirement(payload.description)
    req = Requirement(
        project_id=payload.project_id,
        title=payload.title,
        description=payload.description,
        module_name=payload.module_name,
        category=payload.category or detected_cat,
        priority=payload.priority,
        business_impact=payload.business_impact,
        extracted_keywords=keywords,
        created_by=current_user.id,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.patch("/requirements/{req_id}", response_model=RequirementOut)
def update_requirement(
    req_id: int,
    payload: RequirementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    req = db.query(Requirement).filter(Requirement.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(req, k, v)
    if payload.description:
        req.extracted_keywords = extract_keywords(payload.description, top_k=8)
    db.commit()
    db.refresh(req)
    return req


@router.delete("/requirements/{req_id}")
def delete_requirement(
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    req = db.query(Requirement).filter(Requirement.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    db.delete(req)
    db.commit()
    return {"message": "Requirement deleted"}


# --- Test Cases ---
@router.get("/test-cases", response_model=List[TestCaseOut])
def list_test_cases(
    project_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    test_type: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(TestCase)
    if project_id:
        q = q.filter(TestCase.project_id == project_id)
    if category:
        q = q.filter(TestCase.category == category)
    if priority:
        q = q.filter(TestCase.priority == priority)
    if test_type:
        q = q.filter(TestCase.test_type == test_type)
    if search:
        like = f"%{search}%"
        q = q.filter((TestCase.title.ilike(like)) | (TestCase.code.ilike(like)))
    return q.order_by(TestCase.created_at.desc()).all()


@router.post("/test-cases", response_model=TestCaseOut, status_code=201)
def create_test_case(
    payload: TestCaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    return test_case_service.create_test_case(db, payload, current_user)


@router.get("/test-cases/{case_id}", response_model=TestCaseOut)
def get_test_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tc = db.query(TestCase).filter(TestCase.id == case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.patch("/test-cases/{case_id}", response_model=TestCaseOut)
def update_test_case(
    case_id: int,
    payload: TestCaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    return test_case_service.update_test_case(db, case_id, payload, current_user)


@router.delete("/test-cases/{case_id}")
def delete_test_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    tc = db.query(TestCase).filter(TestCase.id == case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    db.delete(tc)
    db.commit()
    return {"message": "Test case deleted"}


@router.post("/test-cases/{case_id}/clone", response_model=TestCaseOut, status_code=201)
def clone_case(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    return test_case_clone_service.clone_test_case(db, case_id, current_user)


@router.get("/test-cases/{case_id}/versions", response_model=List[TestCaseVersionOut])
def get_test_case_versions(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(TestCaseVersion)
        .filter(TestCaseVersion.test_case_id == case_id)
        .order_by(TestCaseVersion.version_number.desc())
        .all()
    )


@router.get("/test-cases/export/{project_id}")
def export_test_cases(
    project_id: int,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    if format == "csv":
        content = test_case_service.export_test_cases_csv(cases)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=project_{project_id}_test_cases.csv"},
        )
    content = test_case_service.export_test_cases_json(cases)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=project_{project_id}_test_cases.json"},
    )


@router.post("/test-cases/import/{project_id}", response_model=List[TestCaseOut])
async def import_test_cases(
    project_id: int,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    raw = (await file.read()).decode("utf-8", errors="replace")
    return test_case_service.import_test_cases_payload(db, project_id, raw, format, current_user)


# --- Test Suites ---
def _suite_out(suite: TestSuite) -> dict:
    ids = [link.test_case_id for link in suite.case_links]
    return {
        "id": suite.id,
        "project_id": suite.project_id,
        "name": suite.name,
        "description": suite.description,
        "suite_type": suite.suite_type,
        "created_by": suite.created_by,
        "created_at": suite.created_at,
        "updated_at": suite.updated_at,
        "test_case_ids": ids,
        "test_case_count": len(ids),
    }


@router.get("/test-suites", response_model=List[TestSuiteOut])
def list_test_suites(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(TestSuite)
    if project_id:
        q = q.filter(TestSuite.project_id == project_id)
    return [_suite_out(s) for s in q.order_by(TestSuite.created_at.desc()).all()]


@router.post("/test-suites", response_model=TestSuiteOut, status_code=201)
def create_test_suite(
    payload: TestSuiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    suite = test_case_service.create_test_suite(db, payload, current_user)
    return _suite_out(suite)


@router.get("/test-suites/{suite_id}/stats")
def get_suite_stats(
    suite_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return suite_analytics_service.compute_suite_statistics(db, suite_id)


@router.patch("/test-suites/{suite_id}", response_model=TestSuiteOut)
def update_test_suite(
    suite_id: int,
    payload: TestSuiteUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    suite = test_case_service.update_test_suite(db, suite_id, payload)
    return _suite_out(suite)


@router.delete("/test-suites/{suite_id}")
def delete_test_suite(
    suite_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    suite = db.query(TestSuite).filter(TestSuite.id == suite_id).first()
    if not suite:
        raise HTTPException(status_code=404, detail="Test suite not found")
    db.delete(suite)
    db.commit()
    return {"message": "Test suite deleted"}
