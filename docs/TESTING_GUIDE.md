# Automated Testing & QA Guide

VendorBridge uses `pytest` with isolated in-memory SQLite (`TestingConfig`) so local databases are untouched.

## Core Commands
```bash
python -m pytest -v
python -m pytest --cov=app --cov-report=term-missing
python scripts/verify_platform.py
python scripts/check_quality.py
```

## Shared Fixtures (`tests/conftest.py`)
- `seeded_env`: Pre-populates two isolated businesses (`biz_a`, `biz_b`), owner/manager accounts, three vendors (`v1`, `v2`, `v3`), admin account, and catalog products.
- `login_as(client, email, password)`: Switches authenticated Flask-Login session cleanly.
