# Browser Automation Guide (Selenium & Playwright)

## 1. Capabilities Inspection
Query `GET /api/v1/browser/capabilities` to check whether `selenium` or `playwright` packages are present locally alongside the built-in `dom_probe` HTTPX/HTML verifier.

## 2. Page Object Model (POM) Generator
Use `POST /api/v1/browser/generate-pom` to generate reusable Python classes for Playwright (`page.locator`, `get_by_test_id`) or Selenium (`WebDriverWait`, `EC`).

## 3. Flow Compilation & Execution
`POST /api/v1/browser/execute-flow` compiles declarative browser steps (`goto`, `fill`, `click`, `assert_title`, `assert_element_exists`, `assert_text`, `screenshot`), validates safety via Python `ast`, records results, and generates PNG diagnostic artifacts on failures.
