# VendorBridge Developer Guide

## Local Environment

```bash
python -m venv venv
venv\Scripts\activate      # Windows PowerShell
pip install -r requirements.txt
```

## Database Initialization & Seeding

```bash
python scripts/seed_data.py
python run.py
```

The SQLite database is created automatically inside `instance/vendorbridge.db`.

## Running Tests & Diagnostics

```bash
python -m pytest -v
python scripts/verify_platform.py
```

All automated tests run cleanly against `TestingConfig` (`sqlite:///:memory:`) without touching development database state.

## Static Hygiene & Compilation Checks
```bash
python scripts/check_quality.py
```

## Coverage Measurement
```bash
python -m pytest --cov=app --cov-report=term-missing
```
Configuration lives in `pytest.ini` and `pyproject.toml`.
