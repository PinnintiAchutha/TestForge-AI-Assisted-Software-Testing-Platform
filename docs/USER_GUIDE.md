# User Guide

## 1. Signing In & Role Capabilities
Navigate to `http://localhost:5173`. Use one of the 1-click demo accounts or register a new user.
- **Admin**: Full access including System Administration, User & Role management, Audit Logs, and Infrastructure Health.
- **QA Engineer**: Full testing lifecycle—Projects, Requirements, AI Test Generator, Automated Execution, API Testing, Bugs, Coverage, and Reports.
- **Developer**: Execute tests & coverage, inspect failures, and resolve assigned bugs.
- **Project Manager**: Manage projects, assign teams, review analytics, prioritization, and reports.

## 2. Generating Test Cases with Local AI
1. Open **AI Test Generator**.
2. Select a project and either choose an existing requirement or enter a requirement description (e.g., *"Transfers must accept amounts between 1 and 50000 and reject unauthorized roles with HTTP 403"*).
3. Choose test design techniques (Positive, Negative, Boundary, Equivalence, Edge Case).
4. Click **Analyze & Generate Tests** to extract TF-IDF keywords, detect constraints, check duplicates, score quality, and optionally save directly into the project.

## 3. Running Automated Tests & Coverage
1. Open **Automation Engine** to author AST-validated Pytest/Selenium/Playwright/HTTPX scripts or specify a local workspace folder such as `sample_projects/calculator_service`.
2. Configure parallel workers and timeout, then click **Execute Tests**.
3. Open **Coverage & Priority**, enter `sample_projects/calculator_service`, and click **Run coverage.py Analysis** to inspect line/branch coverage and module breakdowns.
