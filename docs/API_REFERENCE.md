# VendorBridge JSON & Export Endpoints

| Endpoint | Method | Access | Description |
|---|---|---|---|
| `/health` | `GET` | Public | Application readiness probe (`status: ok`) |
| `/dashboard/api/charts` | `GET` | Authenticated | Role-scoped monthly spend & vendor spend chart data |
| `/vendors/api/list` | `GET` | Owner / Manager | JSON directory of accessible vendors |
| `/products/api/list` | `GET` | Authenticated | Active catalog products JSON for dynamic line builders |
| `/quotations/compare/<request_id>/api` | `GET` | Owner / Manager | Structured side-by-side comparison scores and savings JSON |
| `/purchase-orders/<order_id>/pdf` | `GET` | Authorized Parties | Downloadable formatted ReportLab PDF Purchase Order |
| `/reports/api/summary` | `GET` | Owner / Manager | Procurement KPI, spend, savings, and delivery summary JSON |
| `/reports/export/<type>/<fmt>` | `GET` | Owner / Manager | CSV or PDF report export (`spending`, `vendor`, `quotation`, `delivery`) |
| `/notifications/count` | `GET` | Authenticated | Live unread notification badge count |
| `/admin/api/summary` | `GET` | Admin | Platform-wide user, business, vendor, and order counts |
| `/api/stats` | `GET` | Public | Live aggregate platform business, vendor, RFQ, and PO counts |
| `/categories/api/list` | `GET` | Authenticated | Product categories scoped to active business |
| `/rfqs/api/list` | `GET` | Buyer / Invited Vendor | Role-scoped quotation requests JSON |
| `/purchase-orders/api/list` | `GET` | Buyer / Vendor / Admin | Purchase Orders list hiding internal drafts from vendors |
| `/deliveries/api/list` | `GET` | Buyer / Vendor / Admin | Scoped shipment list with discrepancy flags |
| `/ratings/api/summary` | `GET` | Owner / Manager | Business vendor review tally and average rating |
| `/business/api/members` | `GET` | Business Owner | Team member roster JSON |

> All authenticated endpoints strictly isolate data per active buyer business or explicitly assigned vendor.

> Contributors verify endpoint access boundaries via `tests/test_api_diagnostics.py`.
