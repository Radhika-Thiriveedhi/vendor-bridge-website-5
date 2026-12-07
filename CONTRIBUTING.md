# Contributing to VendorBridge

Thank you for contributing to **VendorBridge**.

## Development Setup

```bash
python -m venv venv
pip install -r requirements.txt
python scripts/seed_data.py
python run.py
```

## Quality Checks

Before submitting changes, run both verification checks cleanly:

```bash
python -m pytest -v
python scripts/verify_platform.py
```

## Guidelines

- Maintain strict multi-tenant business isolation on every query and route (`ensure_business_record_access` / `can_view_*`).
- Never hardcode secrets or commit `.db` / `.env` files.
- Keep business calculations (tax, discounts, shipping, bid scoring, cumulative receipts) inside `app/services/`.

## Pull Request Workflow
1. Branch from `main` using descriptive prefixes (`feat/`, `fix/`, `test/`, `docs/`, `style/`, `ci/`).
2. Keep commits focused with Conventional Commit subjects.
3. Run `python scripts/check_quality.py` before pushing.

## Additional References
- [Multi-Tenancy Security](docs/MULTI_TENANCY_SECURITY.md)
- [RBAC Matrix](docs/RBAC_MATRIX.md)
- [Testing Guide](docs/TESTING_GUIDE.md)
