# VendorBridge System Architecture

VendorBridge uses a modular Flask Application Factory architecture with clean separation between HTTP controllers, business services, forms, and relational models:

- **Application Factory (`app/__init__.py`)**: Binds `SQLAlchemy`, `LoginManager`, and `CSRFProtect`; registers 16 domain blueprints; injects global navigation/notification context; enforces security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`); and configures `403`, `404`, and `500` handlers.
- **Data Layer (`app/models/`)**: 18 SQLAlchemy model modules covering `User`, `Business`, `BusinessMember`, `Vendor`, `BusinessVendor`, `VendorContact`, `Category`, `Product`, `VendorProduct`, `QuotationRequest`, `QuotationRequestVendor`, `QuotationItem`, `Quotation`, `QuotationLine`, `PurchaseOrder`, `PurchaseOrderItem`, `Delivery`, `DeliveryItem`, `VendorRating`, `Notification`, and `ActivityLog`.
- **Service Layer (`app/services/`)**:
  - `comparison_service.py`: Evaluates quotation eligibility, flags the lowest eligible bid, highlights lowest unit prices per item, calculates weighted value scores, and awards RFQs.
  - `purchase_order_service.py`: Converts winning quotes to POs, computes server-side taxes/discounts/shipping, enforces PO approval state transitions, and generates ReportLab PDFs.
  - `delivery_service.py`: Tracks dispatches, computes cumulative partial receipts across shipments, flags damaged/missing items, and updates PO completion state.
  - `report_service.py`: Aggregates monthly spend, vendor breakdown, RFQ savings, and generates CSV/PDF reports.
- **Tenant Isolation (`app/utils/permissions.py`)**: Enforces strict business scoping on every business-specific record and restricts vendors to RFQs explicitly invited via `QuotationRequestVendor`.

## Frontend Modules (`app/static/`)
- **Stylesheets**: Modular tokens and print layouts across `style.css`, `dashboard.css`, `purchase_orders.css`, `quotations.css`, `reports.css`, `vendors.css`, and `responsive.css`.
- **Scripts**: Vanilla ES6 helpers in `main.js`, `charts.js`, `comparison.js`, `dashboard.js`, `delivery.js`, `purchase_order.js`, `quotation.js`, and `vendor.js`.

## Utility Helpers (`app/utils/`)
- `currency.py`: Multi-currency symbol formatting, `normalize_currency_code`, and `calculate_financial_totals`.
- `validators.py`: Numeric coercion, date parsing, percentage clamping, email validation, and search sanitization.
- `file_handler.py`: Extension verification and traversal-safe upload resolution.
