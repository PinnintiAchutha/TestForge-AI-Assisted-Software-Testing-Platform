"""Deep-clone service for duplicating test cases with steps and version history."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.test_management import TestCase
from app.models.user import User
from app.schemas.test_management import TestCaseCreate, TestStepIn
from app.services.test_case_service import create_test_case


def clone_test_case(db: Session, source_case_id: int, actor: User, title_suffix: str = " (Copy)") -> TestCase:
    """Create an independent clone of an existing TestCase including all steps."""
    src = db.query(TestCase).filter(TestCase.id == source_case_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source test case not found")

    steps = [
        TestStepIn(
            step_number=s.step_number,
            action=s.action,
            test_data=s.test_data,
            expected_result=s.expected_result,
        )
        for s in src.steps
    ]
    payload = TestCaseCreate(
        project_id=src.project_id,
        requirement_id=src.requirement_id,
        title=f"{src.title}{title_suffix}"[:255],
        description=src.description,
        preconditions=src.preconditions,
        expected_result=src.expected_result,
        category=src.category,
        test_type=src.test_type,
        priority=src.priority,
        severity=src.severity,
        status="draft",
        is_automated=src.is_automated,
        ai_generated=src.ai_generated,
        tags=list(src.tags or []),
        steps=steps,
    )
    return create_test_case(db, payload, actor)
