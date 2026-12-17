"""API Testing routes: collections, requests, HTTPX execution, and history."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.api_testing import APICollection, APIExecutionHistory, APIRequest
from app.models.user import User
from app.schemas.platform import (
    APICollectionCreate,
    APICollectionOut,
    APIExecutionHistoryOut,
    APIRequestCreate,
    APIRequestOut,
)
from app.services import (
    advanced_api_service,
    api_testing_service,
    curl_export_service,
    openapi_import_service,
)

router = APIRouter(prefix="/api-testing", tags=["API Testing"])


class AdvancedExecutePayload(BaseModel):
    env_vars: Dict[str, str] = Field(default_factory=dict)
    assertions: List[Dict[str, Any]] = Field(default_factory=list)


class BenchmarkPayload(BaseModel):
    total_requests: int = Field(default=20, ge=1, le=100)
    concurrency: int = Field(default=4, ge=1, le=16)
    env_vars: Dict[str, str] = Field(default_factory=dict)


class ContractDriftPayload(BaseModel):
    baseline: Dict[str, Any]
    candidate: Dict[str, Any]


@router.get("/collections", response_model=List[APICollectionOut])
def list_collections(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(APICollection)
    if project_id:
        q = q.filter(APICollection.project_id == project_id)
    cols = q.order_by(APICollection.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "project_id": c.project_id,
            "name": c.name,
            "description": c.description,
            "base_url": c.base_url,
            "default_headers": c.default_headers or {},
            "created_at": c.created_at,
            "request_count": len(c.requests),
        }
        for c in cols
    ]


@router.post("/collections", response_model=APICollectionOut, status_code=201)
def create_collection(
    payload: APICollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    col = APICollection(
        project_id=payload.project_id,
        name=payload.name,
        description=payload.description,
        base_url=payload.base_url,
        default_headers=payload.default_headers,
        created_by=current_user.id,
    )
    db.add(col)
    db.commit()
    db.refresh(col)
    return {
        "id": col.id,
        "project_id": col.project_id,
        "name": col.name,
        "description": col.description,
        "base_url": col.base_url,
        "default_headers": col.default_headers or {},
        "created_at": col.created_at,
        "request_count": 0,
    }


@router.delete("/collections/{collection_id}")
def delete_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    col = db.query(APICollection).filter(APICollection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    db.delete(col)
    db.commit()
    return {"message": "Collection deleted"}


@router.get("/requests", response_model=List[APIRequestOut])
def list_requests(
    collection_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(APIRequest)
    if collection_id:
        q = q.filter(APIRequest.collection_id == collection_id)
    return q.order_by(APIRequest.created_at.desc()).all()


@router.post("/requests", response_model=APIRequestOut, status_code=201)
def create_request(
    payload: APIRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    col = db.query(APICollection).filter(APICollection.id == payload.collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    req = APIRequest(**payload.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.delete("/requests/{request_id}")
def delete_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    req = db.query(APIRequest).filter(APIRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    db.delete(req)
    db.commit()
    return {"message": "Request deleted"}


@router.post("/requests/{request_id}/execute", response_model=APIExecutionHistoryOut)
def execute_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    return api_testing_service.execute_api_request(db, request_id, actor=current_user)


@router.post("/collections/{collection_id}/execute")
def execute_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    summary = api_testing_service.execute_collection(db, collection_id, actor=current_user)
    return {
        "collection_id": summary["collection_id"],
        "collection_name": summary["collection_name"],
        "total_requests": summary["total_requests"],
        "passed": summary["passed"],
        "failed": summary["failed"],
        "average_response_time_ms": summary["average_response_time_ms"],
        "executions": [APIExecutionHistoryOut.model_validate(e) for e in summary["executions"]],
    }


@router.get("/requests/{request_id}/history", response_model=List[APIExecutionHistoryOut])
def request_history(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(APIExecutionHistory)
        .filter(APIExecutionHistory.api_request_id == request_id)
        .order_by(APIExecutionHistory.created_at.desc())
        .limit(30)
        .all()
    )


@router.post("/requests/{request_id}/execute-advanced")
def execute_request_advanced(
    request_id: int,
    payload: AdvancedExecutePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    return advanced_api_service.execute_advanced_api_request(
        db,
        api_request_id=request_id,
        env_vars=payload.env_vars,
        assertions=payload.assertions,
        actor=current_user,
    )


@router.post("/requests/{request_id}/benchmark")
def benchmark_request(
    request_id: int,
    payload: BenchmarkPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    return advanced_api_service.run_api_benchmark(
        db,
        api_request_id=request_id,
        total_requests=payload.total_requests,
        concurrency=payload.concurrency,
        env_vars=payload.env_vars,
    )


@router.post("/contract-drift")
def check_contract_drift(
    payload: ContractDriftPayload,
    current_user: User = Depends(get_current_user),
):
    return advanced_api_service.detect_contract_drift(payload.baseline, payload.candidate)


@router.get("/requests/{request_id}/curl")
def export_request_curl(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(APIRequest).filter(APIRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="API request not found")
    full_url = api_testing_service._build_full_url(req.collection, req.url)
    cmd = curl_export_service.build_curl_command(
        method=req.method,
        url=full_url,
        headers=req.headers or {},
        query_params=req.query_params or {},
        body_json=req.body_json,
    )
    return {"request_id": req.id, "curl": cmd}


@router.post("/collections/{collection_id}/import-openapi", response_model=List[APIRequestOut], status_code=201)
def import_openapi_spec(
    collection_id: int,
    spec: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("api_testing:run")),
):
    col = db.query(APICollection).filter(APICollection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    parsed = openapi_import_service.parse_openapi_to_requests(spec, collection_id)
    created = []
    for item in parsed:
        r = APIRequest(**item)
        db.add(r)
        created.append(r)
    db.commit()
    for r in created:
        db.refresh(r)
    return created
