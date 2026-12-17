"""AST-based Pytest test function and @pytest.mark.* tag extractor."""
from __future__ import annotations

import ast
from typing import Any


def _decorator_marker_name(node: ast.AST) -> str | None:
    target = node.func if isinstance(node, ast.Call) else node
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Attribute):
        if target.value.attr == "mark":
            return target.attr
    return None


def parse_pytest_source(source_code: str) -> list[dict[str, Any]]:
    """Extract test_* functions, line numbers, docstrings, and pytest markers via Python AST."""
    tree = ast.parse(source_code)
    discovered: list[dict[str, Any]] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            markers: list[str] = []
            for dec in node.decorator_list:
                name = _decorator_marker_name(dec)
                if name:
                    markers.append(name)
            discovered.append({
                "name": node.name,
                "lineno": node.lineno,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
                "markers": sorted(set(markers)),
                "docstring": ast.get_docstring(node) or "",
            })

    discovered.sort(key=lambda item: item["lineno"])
    return discovered
