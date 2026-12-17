# Local AI & Testing Methodology

## 1. Requirement Analysis & Test Generation
- **TF-IDF Keyword Extraction**: Ranks domain terms across requirement sentences using `scikit-learn`.
- **Clarity & Ambiguity Analysis**: Flags non-measurable phrasing and checks numeric acceptance thresholds (`app/ai/requirement_clarity.py`).
- **Technique Coverage**: Generates Positive, Negative, Boundary Value Analysis (BVA), Equivalence Partitioning, and Edge-Case scenarios.
- **Duplicate Prevention**: Pairwise cosine similarity detects redundant cases above configurable thresholds (`app/ai/duplicate_scanner.py`).

## 2. ML Failure Prediction & CI Optimization
- Trains a local `RandomForestClassifier` + `LogisticRegression` ensemble on historical run outcomes, failure streaks, duration variance, priority, severity, and TF-IDF title signals (`app/ai/failure_predictor.py`).
- Time-budgeted suite optimizer ranks tests by predicted failure probability per second to maximize defect detection within tight CI windows.

## 3. Coverage & Quality Gates
- Real `coverage.py` line and branch tracking (`--branch`) identifies uncovered modules.
- Release Quality Gates evaluate pass rate, line coverage, open blockers/critical bugs, and automation percentage before release sign-off.
