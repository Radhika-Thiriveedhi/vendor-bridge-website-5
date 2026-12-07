# Procure-to-Pay Workflow Lifecycle

```text
RFQ (open) -> Vendor Bids (submitted) -> Comparison Matrix (awarded/selected)
    -> Purchase Order (pending_approval -> approved -> sent)
    -> Delivery Dispatch (dispatched -> in_transit -> received / issue_reported)
    -> PO Closure (partially_received -> closed) -> Vendor Rating (1..5 stars)
```

## Comparison Matrix Scoring Weights
- **Commercial Price**: 55% weighted against lowest eligible total.
- **Delivery Lead Time**: 25% weighted against fastest eligible quote days.
- **Vendor Rating History**: 20% weighted from verified supplier scorecards (defaulting to neutral `3.2/5` for unrated vendors).

## Order Transition Guards
Transition rules are enforced centrally by `is_valid_po_transition` in `app/services/purchase_order_service.py` to prevent illegal backwards jumps.

## Delivery Fulfillment Tracking
Each `record_goods_receipt` call sums cumulative item receipts across multiple shipments, flags damaged/missing discrepancies (`issue_reported`), and recalculates `PurchaseOrder.fulfillment_percentage`.
