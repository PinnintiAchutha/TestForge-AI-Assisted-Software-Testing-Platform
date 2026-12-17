from linter import lint_markdown


def test_lint_markdown_clean_and_violations():
    clean = "# Title\n\n## Section\n\nClean body text.\n"
    assert lint_markdown(clean) == []

    bad = "##MissingSpace\nLine with space   \n# First\n# Second\n"
    rules = {item["rule"] for item in lint_markdown(bad)}
    assert rules == {"MD018", "MD009", "MD025"}
    assert lint_markdown("no heading here")[0]["rule"] == "MD041"
