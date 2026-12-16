"""Advanced API testing: variable substitution, multi-assertions, contract drift detection, and concurrent benchmarks."""

import json
import re
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.api_testing import APIExecutionHistory, APIRequest
from app.models.user import User
from app.services.api_testing_service import _build_full_url


def substitute_variables(value: Any, env_vars: Optional[Dict[str, str]] = None) -> Any:
    """Recursively substitute {{var}} placeholders and built-in dynamic tokens."""
    vars_map = dict(env_vars or {})
    vars_map.setdefault("random_uuid", str(uuid.uuid4()))
    vars_map.setdefault("timestamp", str(int(time.time())))

    def _replace_str(s: str) -> str:
        def _repl(match: re.Match) -> str:
            key = match.group(1).strip()
            if key == "random_uuid":
                return str(uuid.uuid4())
            if key == "timestamp":
                return str(int(time.time()))
            return str(vars_map.get(key, match.group(0)))

        return re.sub(r"\{\{([^}]+)\}\}", _repl, s)

    if isinstance(value, str):
        return _replace_str(value)
    if isinstance(value, dict):
        return {str(k): substitute_variables(v, vars_map) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute_variables(v, vars_map) for v in value]
    return value


def _resolve_dot_path(data: Any, path: str) -> Tuple[bool, Any]:
    """Resolve dot-notation path such as 'user.roles.0' or 'items.length'."""
    curr = data
    for part in [p for p in path.split(".") if p]:
        if part == "length" and isinstance(curr, (list, dict, str)):
            curr = len(curr)
            continue
        if isinstance(curr, dict) and part in curr:
            curr = curr[part]
        elif isinstance(curr, list) and part.isdigit() and int(part) < len(curr):
            curr = curr[int(part)]
        else:
            return False, None
    return True, curr


def evaluate_assertions(
    *,
    status_code: int,
    latency_ms: float,
    headers: Dict[str, Any],
    body_text: str,
    assertions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Evaluate structured assertions against an HTTP response."""
    parsed_body: Any = None
    try:
        parsed_body = json.loads(body_text)
    except Exception:
        parsed_body = body_text

    lower_headers = {str(k).lower(): str(v) for k, v in headers.items()}
    outcomes: List[Dict[str, Any]] = []

    for rule in assertions:
        target = str(rule.get("target", "body"))  # status_code, latency_ms, header.<k>, body.<path>
        op = str(rule.get("operator", "eq"))  # eq, neq, contains, gt, gte, lt, lte, exists
        expected = rule.get("expected")

        actual: Any = None
        found = True
        if target == "status_code":
            actual = status_code
        elif target == "latency_ms":
            actual = latency_ms
        elif target.startswith("header."):
            h_name = target[7:].lower()
            found = h_name in lower_headers
            actual = lower_headers.get(h_name)
        elif target.startswith("body."):
            found, actual = _resolve_dot_path(parsed_body, target[5:])
        else:
            actual = parsed_body

        passed = False
        if not found:
            passed = False
        elif op == "exists":
            passed = actual is not None
        elif op == "eq":
            passed = str(actual) == str(expected) if isinstance(expected, str) else actual == expected
        elif op == "neq":
            passed = actual != expected
        elif op == "contains":
            passed = str(expected) in str(actual)
        elif op in {"gt", "gte", "lt", "lte"}:
            try:
                a_num = float(actual)
                e_num = float(expected)
                if op == "gt":
                    passed = a_num > e_num
                elif op == "gte":
                    passed = a_num >= e_num
                elif op == "lt":
                    passed = a_num < e_num
                else:
                    passed = a_num <= e_num
            except (TypeError, ValueError):
                passed = False

        outcomes.append(
            {
                "target": target,
                "operator": op,
                "expected": expected,
                "actual": actual if found else "<missing>",
                "passed": passed,
            }
        )

    return outcomes


def detect_contract_drift(
    baseline: Dict[str, Any],
    candidate: Dict[str, Any],
    prefix: str = "",
) -> Dict[str, Any]:
    """Compare two JSON contract objects recursively to identify schema/type drift."""
    missing_fields: List[str] = []
    new_fields: List[str] = []
    type_mismatches: List[Dict[str, str]] = []

    b_keys = set(baseline.keys())
    c_keys = set(candidate.keys())

    for k in sorted(b_keys - c_keys):
        missing_fields.append(f"{prefix}{k}")
    for k in sorted(c_keys - b_keys):
        new_fields.append(f"{prefix}{k}")

    for k in sorted(b_keys & c_keys):
        b_val = baseline[k]
        c_val = candidate[k]
        path = f"{prefix}{k}"
        if type(b_val) is not type(c_val):
            type_mismatches.append(
                {
                    "field": path,
                    "expected_type": type(b_val).__name__,
                    "actual_type": type(c_val).__name__,
                }
            )
        elif isinstance(b_val, dict) and isinstance(c_val, dict):
            sub = detect_contract_drift(b_val, c_val, prefix=f"{path}.")
            missing_fields.extend(sub["missing_fields"])
            new_fields.extend(sub["new_fields"])
            type_mismatches.extend(sub["type_mismatches"])

    has_breaking_drift = bool(missing_fields or type_mismatches)
    return {
        "has_breaking_drift": has_breaking_drift,
        "missing_fields": missing_fields,
        "new_fields": new_fields,
        "type_mismatches": type_mismatches,
    }


def execute_advanced_api_request(
    db: Session,
    *,
    api_request_id: int,
    env_vars: Optional[Dict[str, str]] = None,
    assertions: Optional[List[Dict[str, Any]]] = None,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Execute an APIRequest with dynamic variable substitution and multi-assertion evaluation."""
    req = db.query(APIRequest).filter(APIRequest.id == api_request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="API request not found")

    collection = req.collection
    merged_vars = dict(env_vars or {})
    if collection.base_url:
        merged_vars.setdefault("base_url", collection.base_url)

    raw_url = substitute_variables(req.url, merged_vars)
    full_url = _build_full_url(collection, raw_url)

    merged_headers: Dict[str, str] = {}
    if isinstance(collection.default_headers, dict):
        merged_headers.update(substitute_variables(collection.default_headers, merged_vars))
    if isinstance(req.headers, dict):
        merged_headers.update(substitute_variables(req.headers, merged_vars))

    query_params = substitute_variables(req.query_params or {}, merged_vars)
    body_json = substitute_variables(req.body_json, merged_vars) if req.body_json else None

    t0 = time.perf_counter()
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        resp = client.request(
            method=req.method.upper(),
            url=full_url,
            headers=merged_headers,
            params=query_params or None,
            json=body_json if req.method.upper() in {"POST", "PUT", "PATCH"} else None,
        )
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    assertion_outcomes = evaluate_assertions(
        status_code=resp.status_code,
        latency_ms=latency_ms,
        headers=dict(resp.headers),
        body_text=resp.text,
        assertions=assertions or [],
    )
    failed_assertions = [
        f"Assertion failed ({a['target']} {a['operator']} {a['expected']}, got {a['actual']})"
        for a in assertion_outcomes
        if not a["passed"]
    ]
    status_valid = resp.status_code == req.expected_status
    time_valid = latency_ms <= req.max_response_time_ms
    passed = status_valid and time_valid and len(failed_assertions) == 0

    history = APIExecutionHistory(
        api_request_id=req.id,
        status_code=resp.status_code,
        response_time_ms=latency_ms,
        passed=passed,
        status_valid=status_valid,
        schema_valid=True,
        response_time_valid=time_valid,
        response_headers=dict(resp.headers),
        response_body=resp.text[:15000],
        validation_errors=failed_assertions,
        executed_by=actor.id if actor else None,
    )
    db.add(history)
    db.commit()
    db.refresh(history)

    return {
        "execution_id": history.id,
        "resolved_url": full_url,
        "status_code": resp.status_code,
        "response_time_ms": latency_ms,
        "passed": passed,
        "assertion_results": assertion_outcomes,
        "response_body": resp.text[:4000],
    }


def run_api_benchmark(
    db: Session,
    *,
    api_request_id: int,
    total_requests: int = 20,
    concurrency: int = 4,
    env_vars: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Run a bounded concurrent micro-benchmark computing p50/p95/p99 latency and RPS."""
    req = db.query(APIRequest).filter(APIRequest.id == api_request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="API request not found")

    total = min(max(1, total_requests), 100)
    workers = min(max(1, concurrency), 16)
    collection = req.collection
    merged_vars = dict(env_vars or {})
    if collection.base_url:
        merged_vars.setdefault("base_url", collection.base_url)

    full_url = _build_full_url(collection, substitute_variables(req.url, merged_vars))
    headers = {}
    if isinstance(collection.default_headers, dict):
        headers.update(substitute_variables(collection.default_headers, merged_vars))
    if isinstance(req.headers, dict):
        headers.update(substitute_variables(req.headers, merged_vars))

    def _one_call() -> Tuple[int, float, bool]:
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.request(
                    method=req.method.upper(),
                    url=full_url,
                    headers=headers,
                    params=req.query_params or None,
                    json=req.body_json if req.method.upper() in {"POST", "PUT", "PATCH"} else None,
                )
            ms = round((time.perf_counter() - start) * 1000, 2)
            return r.status_code, ms, r.status_code == req.expected_status
        except Exception:
            ms = round((time.perf_counter() - start) * 1000, 2)
            return 0, ms, False

    wall_start = time.perf_counter()
    latencies: List[float] = []
    status_counts: Counter = Counter()
    success_count = 0

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_one_call) for _ in range(total)]
        for fut in as_completed(futures):
            code, ms, ok = fut.result()
            latencies.append(ms)
            status_counts[str(code)] += 1
            if ok:
                success_count += 1

    wall_s = max(0.001, time.perf_counter() - wall_start)
    arr = np.array(latencies, dtype=float)
    return {
        "api_request_id": req.id,
        "resolved_url": full_url,
        "total_requests": total,
        "concurrency": workers,
        "success_count": success_count,
        "error_count": total - success_count,
        "success_rate_pct": round((success_count / total) * 100, 1),
        "throughput_rps": round(total / wall_s, 2),
        "latency_ms": {
            "min": round(float(np.min(arr)), 2),
            "avg": round(float(np.mean(arr)), 2),
            "p50": round(float(np.percentile(arr, 50)), 2),
            "p95": round(float(np.percentile(arr, 95)), 2),
            "p99": round(float(np.percentile(arr, 99)), 2),
            "max": round(float(np.max(arr)), 2),
        },
        "status_distribution": dict(status_counts),
    }
