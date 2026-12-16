"""API Testing Engine using HTTPX and jsonschema validation."""

import json
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx
import jsonschema
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.api_testing import APICollection, APIExecutionHistory, APIRequest
from app.models.user import User


def _build_full_url(collection: APICollection, request_url: str) -> str:
    if request_url.startswith("http://") or request_url.startswith("https://"):
        return request_url
    if collection.base_url:
        base = collection.base_url.rstrip("/") + "/"
        return urljoin(base, request_url.lstrip("/"))
    raise HTTPException(
        status_code=400,
        detail="Relative API URL provided but collection has no base_url configured.",
    )


def execute_api_request(
    db: Session,
    api_request_id: int,
    actor: Optional[User] = None,
    timeout_seconds: float = 15.0,
) -> APIExecutionHistory:
    """Execute a saved APIRequest with HTTPX, validate status, latency, and JSON schema."""
    req = db.query(APIRequest).filter(APIRequest.id == api_request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="API request not found")

    collection = req.collection
    full_url = _build_full_url(collection, req.url)

    merged_headers: Dict[str, str] = {}
    if isinstance(collection.default_headers, dict):
        merged_headers.update({str(k): str(v) for k, v in collection.default_headers.items()})
    if isinstance(req.headers, dict):
        merged_headers.update({str(k): str(v) for k, v in req.headers.items()})

    validation_errors: List[str] = []
    status_code: Optional[int] = None
    resp_headers: Dict[str, Any] = {}
    resp_body: str = ""
    elapsed_ms = 0.0

    start = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout_seconds, follow_redirects=True) as client:
            response = client.request(
                method=req.method.upper(),
                url=full_url,
                headers=merged_headers,
                params=req.query_params or None,
                json=req.body_json if req.method.upper() in {"POST", "PUT", "PATCH"} else None,
            )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        status_code = response.status_code
        resp_headers = dict(response.headers)
        resp_body = response.text[:15000]
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        validation_errors.append(f"HTTP transport error: {exc}")
        history = APIExecutionHistory(
            api_request_id=req.id,
            status_code=None,
            response_time_ms=elapsed_ms,
            passed=False,
            status_valid=False,
            schema_valid=False,
            response_time_valid=False,
            response_headers={},
            response_body=str(exc),
            validation_errors=validation_errors,
            executed_by=actor.id if actor else None,
        )
        db.add(history)
        db.commit()
        db.refresh(history)
        return history

    status_valid = status_code == req.expected_status
    if not status_valid:
        validation_errors.append(f"Expected status {req.expected_status}, got {status_code}")

    response_time_valid = elapsed_ms <= req.max_response_time_ms
    if not response_time_valid:
        validation_errors.append(
            f"Response time {elapsed_ms}ms exceeded SLA limit of {req.max_response_time_ms}ms"
        )

    schema_valid = True
    if req.response_schema:
        try:
            parsed_json = json.loads(resp_body)
            jsonschema.validate(instance=parsed_json, schema=req.response_schema)
        except json.JSONDecodeError:
            schema_valid = False
            validation_errors.append("Response body is not valid JSON for schema validation")
        except jsonschema.ValidationError as exc:
            schema_valid = False
            validation_errors.append(f"JSON Schema validation failed: {exc.message}")

    passed = status_valid and response_time_valid and schema_valid
    history = APIExecutionHistory(
        api_request_id=req.id,
        status_code=status_code,
        response_time_ms=elapsed_ms,
        passed=passed,
        status_valid=status_valid,
        schema_valid=schema_valid,
        response_time_valid=response_time_valid,
        response_headers=resp_headers,
        response_body=resp_body,
        validation_errors=validation_errors,
        executed_by=actor.id if actor else None,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def execute_collection(db: Session, collection_id: int, actor: Optional[User] = None) -> Dict[str, Any]:
    """Run every APIRequest in a collection sequentially and summarize results."""
    collection = db.query(APICollection).filter(APICollection.id == collection_id).first()
    if not collection:
        raise HTTPException(status_code=404, detail="API collection not found")

    executions = [execute_api_request(db, r.id, actor=actor) for r in collection.requests]
    passed = sum(1 for e in executions if e.passed)
    failed = len(executions) - passed
    avg_ms = round(sum(e.response_time_ms for e in executions) / len(executions), 2) if executions else 0.0

    return {
        "collection_id": collection.id,
        "collection_name": collection.name,
        "total_requests": len(executions),
        "passed": passed,
        "failed": failed,
        "average_response_time_ms": avg_ms,
        "executions": executions,
    }
