"""Infer JSON Schema Draft-7 definitions from sample API response payloads."""

from typing import Any, Dict


def infer_json_schema(sample: Any) -> Dict[str, Any]:
    """Recursively infer a JSON Schema object from an arbitrary JSON-compatible Python value."""
    if sample is None:
        return {"type": "null"}
    if isinstance(sample, bool):
        return {"type": "boolean"}
    if isinstance(sample, int):
        return {"type": "integer"}
    if isinstance(sample, float):
        return {"type": "number"}
    if isinstance(sample, str):
        return {"type": "string"}
    if isinstance(sample, list):
        if not sample:
            return {"type": "array"}
        return {"type": "array", "items": infer_json_schema(sample[0])}
    if isinstance(sample, dict):
        props = {str(k): infer_json_schema(v) for k, v in sample.items()}
        return {
            "type": "object",
            "required": sorted(props.keys()),
            "properties": props,
        }
    return {}
