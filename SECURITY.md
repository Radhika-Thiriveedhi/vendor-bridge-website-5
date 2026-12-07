# Security Policy

## Built-In Safeguards

- **Password Hashing**: Credentials are salted and hashed with Werkzeug PBKDF2 (`generate_password_hash` / `check_password_hash`).
- **CSRF Protection**: Enabled across all web forms via `Flask-WTF` `CSRFProtect`.
- **Role & Tenant Isolation**: Every business-owned RFQ, quotation, PO, delivery, and rating validates `business_id` membership; vendors only view RFQs explicitly assigned via `QuotationRequestVendor`.
- **Safe File Handling**: Uploaded documents are sanitized with `secure_filename`, extension-checked, and resolved inside `UPLOAD_FOLDER` against path traversal.
- **HTTP Headers & Cookies**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `HttpOnly`, and `SameSite=Lax` cookies.

## Reporting Vulnerabilities

Please email `radhikathiriveedhi@gmail.com` with steps to reproduce.

## Response Header Policy
Every response from `create_app()` attaches:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: SAMEORIGIN`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: geolocation=(), microphone=(), camera=()`
- `Cross-Origin-Opener-Policy: same-origin`

## Supported Releases
| Version | Status |
|---|---|
| `1.2.x` (`main`) | Active Maintenance |
| `< 1.0.0` | Unsupported |
