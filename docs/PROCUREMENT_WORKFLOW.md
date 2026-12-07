# Procure-to-Pay Workflow Lifecycle

```text
RFQ (open) -> Vendor Bids (submitted) -> Comparison Matrix (awarded/selected)
    -> Purchase Order (pending_approval -> approved -> sent)
    -> Delivery Dispatch (dispatched -> in_transit -> received / issue_reported)
    -> PO Closure (partially_received -> closed) -> Vendor Rating (1..5 stars)
```
