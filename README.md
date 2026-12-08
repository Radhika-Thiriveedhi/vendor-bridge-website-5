# VendorBridge — B2B Procurement & Supplier Management Platform

[![Python](https://img.shields.io/badge/Python-3.11-b84a27.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-1c1917.svg)](https://flask.palletsprojects.com)
[![Tests](https://img.shields.io/badge/Tests-135_Passing-1f6f54.svg)](#testing--verification)
[![CI](https://github.com/Radhika-Thiriveedhi/vendor-bridge-website-5/actions/workflows/ci.yml/badge.svg)](https://github.com/Radhika-Thiriveedhi/vendor-bridge-website-5/actions/workflows/ci.yml)

**VendorBridge** is a full-stack multi-tenant procurement and supplier operations web application built with **Python, Flask, SQLAlchemy, Bootstrap 5, Chart.js, and ReportLab**. It connects buyer organizations, purchase managers, suppliers, and platform administrators across the complete procure-to-pay lifecycle.

---

## Core Capabilities

- **Four Role-Based Portals**:
  1. **Business Owner**: Manages organization profile, team member invitations, vendor approvals, high-level PO approval/rejection, spending reports, and CSV/PDF audits.
  2. **Purchase Manager**: Publishes RFQs, invites suppliers, evaluates side-by-side quotation comparisons, creates purchase orders, inspects deliveries, and rates vendors.
  3. **Vendor / Supplier**: Supplies products across multiple buyer organizations, views only RFQs explicitly sent to them, submits itemized quotations, updates dispatch tracking, and views buyer ratings.
  4. **Platform Admin**: Approves and verifies vendor registrations, governs businesses and user accounts, and monitors platform-wide activity logs.
- **Strict Multi-Tenant Isolation**: Every RFQ, quotation, purchase order, delivery, and rating is scoped by `business_id` and enforced across both database queries and authorization guards.
- **Side-by-Side Quotation Comparison Engine**: Evaluates bid eligibility, flags the lowest eligible offer, highlights lowest unit prices per item, scores bids across price (55%), delivery speed (25%), and vendor rating (20%), and converts the selected bid into a Purchase Order in one click.
- **Purchase Orders & Printable PDFs**: Server-verified subtotal, discount, tax, and shipping totals, approval workflow transitions, clean browser print sheet, and downloadable ReportLab PDF POs.
- **Partial Goods Receiving & Discrepancies**: Tracks cumulative received quantities across multiple shipments, records damaged/missing items, and updates PO fulfillment percentages automatically.
- **Humanized Editorial Design**: Warm terracotta, espresso charcoal, forest sage, and alabaster paper palette (`Plus Jakarta Sans`, `Newsreader`, `JetBrains Mono`) without repetitive AI-blue templates.

---

## Project Structure

```text
VendorBridge/
├── app.py                   # WSGI entry point
├── run.py                   # Local development launcher
├── config.py                # Environment configuration classes
├── extensions.py            # Shared SQLAlchemy, LoginManager, and CSRF instances
├── requirements.txt         # Python package dependencies
├── app/
│   ├── __init__.py          # Flask application factory, error handlers, security headers
│   ├── models/              # 18 relational SQLAlchemy domain models
│   ├── routes/              # 16 modular Flask blueprints
│   ├── services/            # Business logic (comparison, PO/PDF, delivery, reports, ratings)
│   ├── forms/               # Flask-WTF validated forms
│   ├── utils/               # RBAC decorators, isolation guards, currency, file handler
│   ├── templates/           # 58 Jinja2 HTML5 templates
│   └── static/              # Modular CSS stylesheets, JS scripts, and images
├── docs/                    # Architecture, API reference, and developer guide
├── migrations/              # Initial SQL schema reference
├── scripts/
│   ├── seed_data.py         # Multi-business & multi-vendor demo dataset seeder
│   └── verify_platform.py   # Automated blueprint, route, and security header probe
└── tests/                   # Comprehensive Pytest verification suite
```

---

## Quickstart

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Seed Demo Data (Optional)
```bash
python scripts/seed_data.py
```

### 3. Start the Application
```bash
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

---

## Seeded Local Demo Accounts

When `scripts/seed_data.py` is run locally (default password configured via `VENDORBRIDGE_DEMO_PASS` or `DemoPass@2026`):

| Role | Email | Workspace |
|---|---|---|
| **Platform Admin** | `admin@vendorbridge.com` | Platform Governance |
| **Business Owner** | `owner@meridianmfg.com` | Meridian Precision Manufacturing |
| **Purchase Manager** | `manager@meridianmfg.com` | Meridian Precision Manufacturing |
| **Business Owner (2nd Tenant)** | `owner@solsticehosp.com` | Solstice Hospitality Supplies |
| **Vendor 1** | `vendor1@deccansteel.com` | Deccan Steel & Fasteners |
| **Vendor 2** | `vendor2@kaveripack.com` | Kaveri Paper & Packaging |
| **Vendor 3** | `vendor3@vanguardtools.com` | Vanguard Industrial Tools |

---

## Testing & Verification

```bash
python -m pytest -v
python scripts/verify_platform.py
python scripts/check_quality.py
```

---

## Documentation & Governance

- [System Architecture](docs/ARCHITECTURE.md) • [API Reference](docs/API_REFERENCE.md) • [Developer Guide](docs/DEVELOPER_GUIDE.md)
- [Multi-Tenancy Security](docs/MULTI_TENANCY_SECURITY.md) • [RBAC Matrix](docs/RBAC_MATRIX.md) • [Procurement Workflow](docs/PROCUREMENT_WORKFLOW.md)
- [Testing Guide](docs/TESTING_GUIDE.md) • [Deployment Checklist](docs/DEPLOYMENT_CHECKLIST.md) • [Contributors](CONTRIBUTORS.md)
- [Contributing Guidelines](CONTRIBUTING.md) • [Code of Conduct](CODE_OF_CONDUCT.md) • [Security Policy](SECURITY.md) • [Changelog](CHANGELOG.md)
