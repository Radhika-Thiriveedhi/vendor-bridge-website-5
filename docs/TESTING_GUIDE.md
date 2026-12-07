# Automated Testing & QA Guide

VendorBridge uses `pytest` with isolated in-memory SQLite (`TestingConfig`) so local databases are untouched.

## Core Commands
```bash
python -m pytest -v
python -m pytest --cov=app --cov-report=term-missing
python scripts/verify_platform.py
python scripts/check_quality.py
```
