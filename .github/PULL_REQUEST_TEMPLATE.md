## Summary
- Describe the procurement feature, bug fix, or test improvements included in this PR.

## Tenant Isolation & Security Checklist
- [ ] Business queries scope explicitly via `business_id` or `ensure_business_record_access`
- [ ] Vendor views restrict access strictly to invited RFQs / assigned orders
- [ ] `python -m pytest -v` and `python scripts/verify_platform.py` pass locally
