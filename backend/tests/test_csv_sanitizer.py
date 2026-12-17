from app.services.csv_sanitizer import render_safe_csv, sanitize_csv_cell


def test_sanitize_csv_cell_prevents_formula_injection():
    assert sanitize_csv_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_csv_cell("+SUM(A1:A2)") == "'+SUM(A1:A2)"
    assert sanitize_csv_cell("-2+3") == "'-2+3"
    assert sanitize_csv_cell("@SUM(1,2)") == "'@SUM(1,2)"
    assert sanitize_csv_cell("Normal title") == "Normal title"
    assert sanitize_csv_cell(None) == ""


def test_render_safe_csv_output():
    csv_text = render_safe_csv(["Title", "Status"], [["=HYPERLINK()", "open"], ["Login bug", "closed"]])
    assert "'=HYPERLINK()" in csv_text
    assert "Login bug,closed" in csv_text
