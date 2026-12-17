"""Generate safe shell cURL commands from saved APIRequest definitions."""

import json
import shlex
from typing import Dict, Optional
from urllib.parse import urlencode


def build_curl_command(
    *,
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    query_params: Optional[Dict[str, str]] = None,
    body_json: Optional[dict] = None,
) -> str:
    """Render a formatted curl command string for an APIRequest."""
    full_url = url
    if query_params:
        sep = "&" if "?" in full_url else "?"
        full_url = f"{full_url}{sep}{urlencode(query_params)}"

    parts = ["curl", "-X", method.upper(), shlex.quote(full_url)]
    for k, v in (headers or {}).items():
        parts.extend(["-H", shlex.quote(f"{k}: {v}")])
    if body_json is not None and method.upper() in {"POST", "PUT", "PATCH"}:
        parts.extend(["-H", shlex.quote("Content-Type: application/json")])
        parts.extend(["-d", shlex.quote(json.dumps(body_json))])
    return " ".join(parts)
