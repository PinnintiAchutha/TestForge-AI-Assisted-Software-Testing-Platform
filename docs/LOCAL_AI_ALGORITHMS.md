# Local AI & Statistical Intelligence Architecture

TestForge implements **100% local, zero-API-key AI and statistical intelligence** using `scikit-learn`, TF-IDF vectorization, AST analysis, deterministic rule engines, and heuristic scoring.

## 1. Requirement Analysis & Test Case Generation (`backend/app/ai/`)
- **Keyword Extraction & Requirement Classification**: Uses TF-IDF and domain keyword dictionaries to classify requirements into functional, security, boundary, API, and performance categories.
- **Scenario Synthesis**: Generates structured Positive, Negative, Boundary-Value (BVA), Equivalence Partitioning (EP), and Edge-Case test scenarios with concrete steps and expected outcomes.
- **Duplicate Detection (`duplicate_scanner.py`)**: Computes cosine similarity across TF-IDF vectors of existing test case titles and descriptions to flag high-overlap duplicates before suite bloat occurs.
- **Requirement Clarity Scoring (`requirement_clarity.py`)**: Audits ambiguity markers (weasel words, missing acceptance criteria, unquantified constraints) and produces an actionable 0–100 clarity index.

## 2. AI-Assisted Bug Detection & Clustering
- **Failure Pattern & Flaky Test Detection (`flaky_trend_service.py`)**: Tracks pass/fail flip ratios across sequential runs to quarantine intermittent tests automatically.
- **Root-Cause Clustering (`bug_clustering_service.py`)**: Groups recurring failure stack traces and error messages using normalized token signatures and TF-IDF clustering.
- **Risk Matrix & Effort Estimation (`risk_matrix_service.py`, `effort_estimator.py`)**: Maps historical failure probability against business impact into 2x2 risk quadrants and estimates QA execution effort from step/assertion complexity.

## 3. Synthetic Data & Anonymization
- **Boundary Data Generator**: Produces nominal, boundary (`min`, `max`, `min-1`, `max+1`), and invalid-edge datasets for parameterized execution.
- **Deterministic Anonymizer (`test_data_anonymizer.py`)**: Masks PII fields (emails, phones, secrets) using salted SHA-256 pseudonyms while preserving format validity for tests.
