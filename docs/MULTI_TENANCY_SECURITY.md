# Multi-Tenancy & Isolation Architecture

Every buyer organization operates inside an isolated tenant boundary backed by `business_id` foreign keys and server-side route checks:

1. **Tenant Resolution (`get_current_business`)**: Derives active organization strictly from authenticated user ownership or active `BusinessMember` link.
2. **Record Enforcement (`ensure_business_record_access`)**: Verifies target `record.business_id` equals caller business ID (aborting with HTTP `403` otherwise).
3. **Vendor Invitation Scoping (`QuotationRequestVendor`)**: Vendors only view RFQs where they hold an explicit invitation record and never see draft Purchase Orders (`status != 'draft'`).
4. **Notification Privacy**: Read receipts verify `notif.user_id == current_user.id`.

## Automated Audit Verification
Run `python -m pytest -v` and `python scripts/check_quality.py` to confirm all cross-tenant route and API tests pass without regression.
