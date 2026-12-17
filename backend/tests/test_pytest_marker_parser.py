from app.services.pytest_marker_parser import parse_pytest_source


def test_parse_pytest_source_extracts_markers_and_async():
    src = '''
import pytest

@pytest.mark.smoke
@pytest.mark.parametrize("x", [1, 2])
def test_login_ok(x):
    """Verify login succeeds."""
    assert x > 0

@pytest.mark.asyncio
async def test_async_health():
    assert True

def helper_fn():
    pass
'''
    items = parse_pytest_source(src)
    assert len(items) == 2
    assert items[0]["name"] == "test_login_ok"
    assert items[0]["markers"] == ["parametrize", "smoke"]
    assert items[0]["docstring"] == "Verify login succeeds."
    assert items[1]["name"] == "test_async_health"
    assert items[1]["is_async"] is True
