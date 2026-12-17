"""Parse OpenAPI 3.x specifications into TestForge APIRequest definitions."""

from typing import Any, Dict, List


def parse_openapi_to_requests(spec: Dict[str, Any], collection_id: int) -> List[Dict[str, Any]]:
    """Extract paths and HTTP operations from an OpenAPI JSON document."""
    requests: List[Dict[str, Any]] = []
    paths = spec.get("paths", {})
    if not isinstance(paths, dict):
        return requests

    valid_methods = {"get", "post", "put", "patch", "delete"}
    for path, ops in paths.items():
        if not isinstance(ops, dict):
            continue
        for method, meta in ops.items():
            if method.lower() not in valid_methods or not isinstance(meta, dict):
                continue
            summary = meta.get("summary") or meta.get("operationId") or f"{method.upper()} {path}"
            responses = meta.get("responses", {})
            expected_status = 200
            for code_str in ["200", "201", "204"]:
                if code_str in responses:
                    expected_status = int(code_str)
                    break

            requests.append(
                {
                    "collection_id": collection_id,
                    "name": str(summary)[:180],
                    "method": method.upper(),
                    "url": str(path),
                    "expected_status": expected_status,
                    "max_response_time_ms": 1500,
                }
            )
    return requests
