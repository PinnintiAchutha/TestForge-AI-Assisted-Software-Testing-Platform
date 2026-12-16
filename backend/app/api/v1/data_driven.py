"""Data-Driven Test Matrix, Synthetic Data Generator, and Parameterized Execution routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.data_driven import ParameterizedRun, TestDataset
from app.models.user import User
from app.schemas.data_driven import (
    DatasetCreateRequest,
    DatasetOut,
    ParameterizedRunOut,
    ParameterizedRunRequest,
    SyntheticGenerateRequest,
)
from app.services import data_driven_service

router = APIRouter(prefix="/data-driven", tags=["Data-Driven Testing & Synthetic Data"])


@router.get("/datasets", response_model=List[DatasetOut])
def list_datasets(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(TestDataset)
    if project_id:
        q = q.filter(TestDataset.project_id == project_id)
    return q.order_by(TestDataset.created_at.desc()).all()


@router.post("/datasets", response_model=DatasetOut, status_code=201)
def create_dataset(
    payload: DatasetCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    return data_driven_service.create_dataset(db, payload, current_user)


@router.post("/datasets/generate-synthetic")
def generate_synthetic(
    payload: SyntheticGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    return data_driven_service.generate_synthetic_dataset(db, payload, current_user)


@router.post("/datasets/{dataset_id}/validate")
def validate_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ds = db.query(TestDataset).filter(TestDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    summary = data_driven_service.validate_dataset_rows(ds.schema_fields or [], ds.rows or [])
    ds.validation_summary = summary
    db.commit()
    return summary


@router.post("/datasets/import/{project_id}", response_model=DatasetOut, status_code=201)
async def import_dataset(
    project_id: int,
    name: str = Query(...),
    format: str = Query(default="csv", pattern="^(csv|json|xlsx)$"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    raw = await file.read()
    return data_driven_service.import_dataset_file(
        db, project_id=project_id, name=name, fmt=format, content_bytes=raw, actor=current_user
    )


@router.get("/datasets/{dataset_id}/export")
def export_dataset(
    dataset_id: int,
    format: str = Query(default="csv", pattern="^(csv|json|xlsx)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ds = db.query(TestDataset).filter(TestDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    payload = data_driven_service.export_dataset_bytes(ds, format)
    media_map = {
        "csv": "text/csv",
        "json": "application/json",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    return Response(
        content=payload,
        media_type=media_map[format],
        headers={"Content-Disposition": f"attachment; filename=dataset_{ds.id}.{format}"},
    )


@router.delete("/datasets/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("test_cases:write")),
):
    ds = db.query(TestDataset).filter(TestDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    db.delete(ds)
    db.commit()
    return {"message": "Dataset deleted"}


@router.get("/parameterized-runs", response_model=List[ParameterizedRunOut])
def list_parameterized_runs(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(ParameterizedRun)
    if project_id:
        q = q.filter(ParameterizedRun.project_id == project_id)
    return q.order_by(ParameterizedRun.created_at.desc()).limit(30).all()


@router.post("/parameterized-runs/execute", response_model=ParameterizedRunOut, status_code=201)
def run_parameterized(
    payload: ParameterizedRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    return data_driven_service.execute_parameterized_run(db, payload, current_user)
