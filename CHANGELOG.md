# Changelog

## [1.2.1] - 2026-12-07
### Added
- Multi-contributor E2E, dashboard, admin moderation, upload traversal, and partial-receipt verification suites (`test_e2e_procurement_flow.py`, `test_dashboard_and_admin.py`).
- Responsive table/print CSS polish, accessible keyboard navigation, and numeric JS sanitization.

## [1.2.0] - 2026-12-07
### Added
- Domain JSON endpoints: `/api/stats`, `/categories/api/list`, `/rfqs/api/list`, `/purchase-orders/api/list`, `/deliveries/api/list`, `/ratings/api/summary`, and `/business/api/members`.
- Expanded HTTP security headers (`Permissions-Policy`, `Cross-Origin-Opener-Policy`), static quality gate (`scripts/check_quality.py`), GitHub templates, and `pyproject.toml`.
- Comprehensive unit, permission, service, and route isolation test suites (`test_utils_currency.py`, `test_utils_validators.py`, `test_permissions.py`, `test_app_factory.py`, `test_notifications_api.py`, `test_models.py`, `test_api_diagnostics.py`).
- Engineering documentation (`MULTI_TENANCY_SECURITY.md`, `RBAC_MATRIX.md`, `PROCUREMENT_WORKFLOW.md`, `TESTING_GUIDE.md`, `DEPLOYMENT_CHECKLIST.md`).

## [1.0.0] - 2026-12-07
### Added
- Full-stack VendorBridge procurement & supplier management platform built with Flask, SQLAlchemy, Bootstrap 5, Chart.js, and ReportLab.
- Four role-based workspaces (`business_owner`, `purchase_manager`, `vendor`, `admin`) with multi-tenant business isolation.
- End-to-end sourcing workflow: Vendor directory, product catalog, targeted RFQs, side-by-side quotation comparison matrix with weighted scoring, 1-click PO conversion, approval gates, printable & PDF POs, partial goods receiving, vendor performance scorecards, and CSV/PDF reports.
- Comprehensive Pytest suite covering auth, isolation, vendors, products, RFQs, quotations, comparison engine, POs, deliveries, and reports.