"""Test case, versioning, CSV/JSON import-export, and test suite services."""

import csv
import io
import json
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.test_management import (
    TestCase,
    TestCaseVersion,
    TestStep,
    TestSuite,
    TestSuiteCase,
)
from app.models.user import User
from app.schemas.test_management import (
    TestCaseCreate,
    TestCaseUpdate,
    TestStepIn,
    TestSuiteCreate,
    TestSuiteUpdate,
)
from app.services.audit_service import record_project_activity


def score_test_case_quality(
    title: str,
    description: Optional[str],
    preconditions: Optional[str],
    expected_result: str,
    steps: List[Dict[str, Any]],
) -> float:
    """Compute a deterministic 0-100 quality score for a test case based on completeness & clarity."""
    score = 20.0
    if title and len(title.strip()) >= 12:
        score += 15.0
    if description and len(description.strip()) >= 20:
        score += 15.0
    if preconditions and len(preconditions.strip()) >= 8:
        score += 10.0
    if expected_result and len(expected_result.strip()) >= 15:
        score += 15.0

    if steps:
        score += min(15.0, len(steps) * 5.0)
        detailed_steps = sum(1 for s in steps if s.get("test_data") or len(str(s.get("expected_result", ""))) > 10)
        if detailed_steps > 0:
            score += min(10.0, detailed_steps * 3.5)

    return round(min(100.0, score), 1)


def _generate_case_code(db: Session, project: Project) -> str:
    count = db.query(TestCase).filter(TestCase.project_id == project.id).count()
    return f"{project.key}-TC-{count + 1:03d}"


def _snapshot_test_case(tc: TestCase) -> Dict[str, Any]:
    return {
        "title": tc.title,
        "description": tc.description,
        "preconditions": tc.preconditions,
        "expected_result": tc.expected_result,
        "category": tc.category,
        "test_type": tc.test_type,
        "priority": tc.priority,
        "severity": tc.severity,
        "status": tc.status,
        "is_automated": tc.is_automated,
        "tags": tc.tags or [],
        "steps": [
            {
                "step_number": s.step_number,
                "action": s.action,
                "test_data": s.test_data,
                "expected_result": s.expected_result,
            }
            for s in tc.steps
        ],
    }


def create_test_case(db: Session, data: TestCaseCreate, actor: Optional[User]) -> TestCase:
    project = db.query(Project).filter(Project.id == data.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    code = _generate_case_code(db, project)
    while db.query(TestCase).filter(TestCase.project_id == project.id, TestCase.code == code).first():
        num = int(code.split("-")[-1]) + 1
        code = f"{project.key}-TC-{num:03d}"

    steps_dicts = [s.model_dump() for s in data.steps]
    q_score = score_test_case_quality(
        data.title, data.description, data.preconditions, data.expected_result, steps_dicts
    )

    tc = TestCase(
        project_id=data.project_id,
        requirement_id=data.requirement_id,
        code=code,
        title=data.title,
        description=data.description,
        preconditions=data.preconditions,
        expected_result=data.expected_result,
        category=data.category,
        test_type=data.test_type,
        priority=data.priority,
        severity=data.severity,
        status=data.status,
        is_automated=data.is_automated,
        ai_generated=data.ai_generated,
        quality_score=q_score,
        tags=data.tags,
        version=1,
        created_by=actor.id if actor else None,
    )
    db.add(tc)
    db.flush()

    for step in data.steps:
        db.add(
            TestStep(
                test_case_id=tc.id,
                step_number=step.step_number,
                action=step.action,
                test_data=step.test_data,
                expected_result=step.expected_result,
            )
        )
    db.flush()
    db.refresh(tc)

    db.add(
        TestCaseVersion(
            test_case_id=tc.id,
            version_number=1,
            snapshot=_snapshot_test_case(tc),
            change_note="Initial version",
            changed_by=actor.id if actor else None,
        )
    )

    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id if actor else None,
        action="test_case.created",
        entity_type="test_case",
        entity_id=tc.id,
        summary=f"Created test case {tc.code}: {tc.title}",
    )
    db.commit()
    db.refresh(tc)
    return tc


def update_test_case(db: Session, test_case_id: int, data: TestCaseUpdate, actor: User) -> TestCase:
    tc = db.query(TestCase).filter(TestCase.id == test_case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")

    update_dict = data.model_dump(exclude_none=True, exclude={"steps", "change_note"})
    for k, v in update_dict.items():
        setattr(tc, k, v)

    if data.steps is not None:
        db.query(TestStep).filter(TestStep.test_case_id == tc.id).delete()
        for step in data.steps:
            db.add(
                TestStep(
                    test_case_id=tc.id,
                    step_number=step.step_number,
                    action=step.action,
                    test_data=step.test_data,
                    expected_result=step.expected_result,
                )
            )
        db.flush()

    db.refresh(tc)
    steps_dicts = [
        {"step_number": s.step_number, "action": s.action, "test_data": s.test_data, "expected_result": s.expected_result}
        for s in tc.steps
    ]
    tc.quality_score = score_test_case_quality(
        tc.title, tc.description, tc.preconditions, tc.expected_result, steps_dicts
    )
    tc.version += 1

    db.add(
        TestCaseVersion(
            test_case_id=tc.id,
            version_number=tc.version,
            snapshot=_snapshot_test_case(tc),
            change_note=data.change_note or f"Updated to version {tc.version}",
            changed_by=actor.id,
        )
    )
    db.commit()
    db.refresh(tc)
    return tc


def export_test_cases_json(cases: List[TestCase]) -> str:
    payload = []
    for tc in cases:
        payload.append(
            {
                "code": tc.code,
                "title": tc.title,
                "description": tc.description,
                "preconditions": tc.preconditions,
                "expected_result": tc.expected_result,
                "category": tc.category,
                "test_type": tc.test_type,
                "priority": tc.priority,
                "severity": tc.severity,
                "status": tc.status,
                "is_automated": tc.is_automated,
                "tags": tc.tags or [],
                "steps": [
                    {
                        "step_number": s.step_number,
                        "action": s.action,
                        "test_data": s.test_data,
                        "expected_result": s.expected_result,
                    }
                    for s in tc.steps
                ],
            }
        )
    return json.dumps(payload, indent=2)


def export_test_cases_csv(cases: List[TestCase]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "code",
            "title",
            "description",
            "preconditions",
            "expected_result",
            "category",
            "test_type",
            "priority",
            "severity",
            "status",
            "is_automated",
            "tags",
            "steps_json",
        ]
    )
    for tc in cases:
        steps_json = json.dumps(
            [
                {
                    "step_number": s.step_number,
                    "action": s.action,
                    "test_data": s.test_data,
                    "expected_result": s.expected_result,
                }
                for s in tc.steps
            ]
        )
        writer.writerow(
            [
                tc.code,
                tc.title,
                tc.description or "",
                tc.preconditions or "",
                tc.expected_result,
                tc.category,
                tc.test_type,
                tc.priority,
                tc.severity,
                tc.status,
                str(tc.is_automated),
                ",".join(tc.tags or []),
                steps_json,
            ]
        )
    return output.getvalue()


def import_test_cases_payload(
    db: Session,
    project_id: int,
    raw_content: str,
    fmt: str,
    actor: User,
) -> List[TestCase]:
    """Import test cases from CSV or JSON text."""
    created: List[TestCase] = []
    if fmt == "json":
        try:
            items = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}")
        if not isinstance(items, list):
            raise HTTPException(status_code=400, detail="JSON payload must be an array of test cases")
        for item in items:
            steps = [TestStepIn(**s) for s in item.get("steps", [])]
            tc_data = TestCaseCreate(
                project_id=project_id,
                title=item["title"],
                description=item.get("description"),
                preconditions=item.get("preconditions"),
                expected_result=item.get("expected_result", "Operation completes successfully"),
                category=item.get("category", "functional"),
                test_type=item.get("test_type", "positive"),
                priority=item.get("priority", "medium"),
                severity=item.get("severity", "major"),
                status=item.get("status", "active"),
                is_automated=bool(item.get("is_automated", False)),
                tags=item.get("tags", []),
                steps=steps,
            )
            created.append(create_test_case(db, tc_data, actor))
    elif fmt == "csv":
        reader = csv.DictReader(io.StringIO(raw_content))
        for row in reader:
            if not row.get("title"):
                continue
            steps_raw = row.get("steps_json") or "[]"
            try:
                steps_list = json.loads(steps_raw)
            except json.JSONDecodeError:
                steps_list = []
            steps = [TestStepIn(**s) for s in steps_list]
            tags = [t.strip() for t in (row.get("tags") or "").split(",") if t.strip()]
            tc_data = TestCaseCreate(
                project_id=project_id,
                title=row["title"],
                description=row.get("description") or None,
                preconditions=row.get("preconditions") or None,
                expected_result=row.get("expected_result") or "Expected behavior verified",
                category=row.get("category") or "functional",
                test_type=row.get("test_type") or "positive",
                priority=row.get("priority") or "medium",
                severity=row.get("severity") or "major",
                status=row.get("status") or "active",
                is_automated=(row.get("is_automated", "").lower() == "true"),
                tags=tags,
                steps=steps,
            )
            created.append(create_test_case(db, tc_data, actor))
    else:
        raise HTTPException(status_code=400, detail="Format must be 'csv' or 'json'")
    return created


def create_test_suite(db: Session, data: TestSuiteCreate, actor: User) -> TestSuite:
    project = db.query(Project).filter(Project.id == data.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    suite = TestSuite(
        project_id=data.project_id,
        name=data.name,
        description=data.description,
        suite_type=data.suite_type,
        created_by=actor.id,
    )
    db.add(suite)
    db.flush()

    for idx, tc_id in enumerate(data.test_case_ids):
        tc = db.query(TestCase).filter(TestCase.id == tc_id, TestCase.project_id == data.project_id).first()
        if tc:
            db.add(TestSuiteCase(test_suite_id=suite.id, test_case_id=tc.id, order_index=idx))

    db.commit()
    db.refresh(suite)
    return suite


def update_test_suite(db: Session, suite_id: int, data: TestSuiteUpdate) -> TestSuite:
    suite = db.query(TestSuite).filter(TestSuite.id == suite_id).first()
    if not suite:
        raise HTTPException(status_code=404, detail="Test suite not found")

    if data.name is not None:
        suite.name = data.name
    if data.description is not None:
        suite.description = data.description
    if data.suite_type is not None:
        suite.suite_type = data.suite_type
    if data.test_case_ids is not None:
        db.query(TestSuiteCase).filter(TestSuiteCase.test_suite_id == suite.id).delete()
        for idx, tc_id in enumerate(data.test_case_ids):
            tc = db.query(TestCase).filter(TestCase.id == tc_id, TestCase.project_id == suite.project_id).first()
            if tc:
                db.add(TestSuiteCase(test_suite_id=suite.id, test_case_id=tc.id, order_index=idx))

    db.commit()
    db.refresh(suite)
    return suite
