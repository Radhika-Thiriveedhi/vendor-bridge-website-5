"""Delivery dispatch, partial goods receiving, and discrepancy management service."""

from datetime import date

from extensions import db
from app.models.delivery import Delivery
from app.models.delivery_item import DeliveryItem
from app.models.purchase_order import PurchaseOrder
from app.services.notification_service import log_activity, notify_business_team, notify_vendor
from app.services.quotation_service import _next_sequence_number
from app.utils.validators import safe_float


def generate_delivery_number() -> str:
    """Generate unique delivery reference code such as DLV-2026-0001."""
    return _next_sequence_number(Delivery, "delivery_number", "DLV")


def create_dispatch_for_order(order: PurchaseOrder, actor_user, data: dict) -> Delivery:
    """Create a dispatch / shipment record for an approved or sent Purchase Order."""
    if order.status in ("draft", "pending_approval", "rejected", "cancelled"):
        raise ValueError("Deliveries can only be scheduled for approved or issued purchase orders.")

    delivery = Delivery(
        order_id=order.id,
        business_id=order.business_id,
        vendor_id=order.vendor_id,
        delivery_number=generate_delivery_number(),
        dispatch_date=data.get("dispatch_date") or date.today(),
        expected_delivery_date=data.get("expected_delivery_date") or order.expected_delivery_date,
        carrier_name=(data.get("carrier_name") or "").strip() or None,
        tracking_number=(data.get("tracking_number") or "").strip() or None,
        status=data.get("status") or "dispatched",
        dispatch_notes=(data.get("dispatch_notes") or "").strip() or None,
    )
    db.session.add(delivery)
    db.session.flush()

    dispatch_qty_map = data.get("dispatched_quantities") or {}
    for po_item in order.items:
        remaining = max(0.0, po_item.quantity - po_item.received_quantity)
        dispatched = safe_float(dispatch_qty_map.get(po_item.id, remaining), default=remaining, minimum=0.0)
        if dispatched <= 0 and remaining > 0:
            dispatched = remaining
        db.session.add(
            DeliveryItem(
                delivery_id=delivery.id,
                po_item_id=po_item.id,
                product_id=po_item.product_id,
                item_name=po_item.item_name,
                ordered_quantity=po_item.quantity,
                dispatched_quantity=dispatched,
                received_quantity=0.0,
                damaged_quantity=0.0,
                missing_quantity=0.0,
                condition_status="in_transit" if delivery.status in ("dispatched", "in_transit") else "pending",
            )
        )

    if order.status == "approved":
        order.status = "sent"

    notify_business_team(
        order.business_id,
        title=f"Shipment Dispatched: {delivery.delivery_number}",
        message=f"{order.vendor.business_name} dispatched {delivery.delivery_number} for PO {order.order_number}.",
        category="delivery",
        link_url=f"/deliveries/{delivery.id}",
        exclude_user_id=actor_user.id,
    )
    log_activity(
        action="delivery_dispatched",
        entity_type="delivery",
        entity_id=delivery.id,
        details=f"Dispatched {delivery.delivery_number} for {order.order_number}",
        user_id=actor_user.id,
        business_id=order.business_id,
    )
    db.session.commit()
    return delivery


def update_delivery_transit_status(delivery: Delivery, actor_user, data: dict) -> Delivery:
    """Allow vendor to update carrier, tracking, expected date, and transit status."""
    new_status = data.get("status") or delivery.status
    if new_status not in ("scheduled", "dispatched", "in_transit", "delivered"):
        new_status = delivery.status
    delivery.status = new_status
    if data.get("dispatch_date"):
        delivery.dispatch_date = data["dispatch_date"]
    if data.get("expected_delivery_date"):
        delivery.expected_delivery_date = data["expected_delivery_date"]
    if data.get("carrier_name") is not None:
        delivery.carrier_name = data["carrier_name"].strip() or None
    if data.get("tracking_number") is not None:
        delivery.tracking_number = data["tracking_number"].strip() or None
    if data.get("dispatch_notes") is not None:
        delivery.dispatch_notes = data["dispatch_notes"].strip() or None

    notify_business_team(
        delivery.business_id,
        title=f"Delivery Status Updated: {delivery.delivery_number}",
        message=f"{delivery.delivery_number} for {delivery.order.order_number} is now '{new_status.replace('_', ' ')}'.",
        category="delivery",
        link_url=f"/deliveries/{delivery.id}",
        exclude_user_id=actor_user.id,
    )
    log_activity(
        action="delivery_status_updated",
        entity_type="delivery",
        entity_id=delivery.id,
        details=f"Updated {delivery.delivery_number} status to {new_status}",
        user_id=actor_user.id,
        business_id=delivery.business_id,
    )
    db.session.commit()
    return delivery


def record_goods_receipt(
    delivery: Delivery,
    receiver_user,
    item_receipts: dict[int, dict],
    delivery_date: date | None = None,
    receiving_notes: str | None = None,
    close_order: bool = False,
) -> Delivery:
    """Record received, damaged, and missing quantities and sync PO fulfillment status."""
    any_issue = False
    for d_item in delivery.items:
        payload = item_receipts.get(d_item.id, {})
        recv = safe_float(payload.get("received_quantity"), default=d_item.received_quantity, minimum=0.0)
        dmg = safe_float(payload.get("damaged_quantity"), default=0.0, minimum=0.0)
        miss = safe_float(payload.get("missing_quantity"), default=0.0, minimum=0.0)

        d_item.received_quantity = recv
        d_item.damaged_quantity = dmg
        d_item.missing_quantity = miss
        d_item.remarks = (payload.get("remarks") or "").strip() or None

        if dmg > 0 or miss > 0:
            any_issue = True
            d_item.condition_status = "damaged" if dmg >= miss else "missing"
        elif recv < d_item.dispatched_quantity:
            d_item.condition_status = "partial"
        else:
            d_item.condition_status = "good"

    delivery.delivery_date = delivery_date or date.today()
    delivery.receiving_notes = (receiving_notes or "").strip() or None
    delivery.received_by = receiver_user.id

    # Recompute cumulative received quantities on every PO item from all deliveries of this PO
    order = delivery.order
    all_po_deliveries = order.deliveries.all()
    for po_item in order.items:
        total_received = 0.0
        for d in all_po_deliveries:
            for d_line in d.items:
                if d_line.po_item_id == po_item.id:
                    total_received += d_line.received_quantity
        po_item.received_quantity = round(total_received, 2)

    fully_received = all(item.received_quantity >= item.quantity for item in order.items)
    any_received = any(item.received_quantity > 0 for item in order.items)

    if any_issue:
        delivery.status = "issue_reported"
    elif fully_received:
        delivery.status = "completed" if close_order else "delivered"
    elif any_received:
        delivery.status = "partially_received"

    if close_order:
        order.status = "closed"
    elif fully_received:
        order.status = "received"
    elif any_received:
        order.status = "partially_received"

    notify_vendor(
        order.vendor,
        title=f"Goods Receipt Recorded: {delivery.delivery_number}",
        message=(
            f"{order.business.business_name} inspected {delivery.delivery_number} ({order.order_number}). "
            + ("Discrepancy/damage flagged." if any_issue else f"Order status: {order.status.replace('_', ' ')}.")
        ),
        category="delivery",
        link_url=f"/deliveries/{delivery.id}",
    )
    log_activity(
        action="goods_received",
        entity_type="delivery",
        entity_id=delivery.id,
        details=f"Recorded receipt for {delivery.delivery_number}; PO {order.order_number} -> {order.status}",
        user_id=receiver_user.id,
        business_id=order.business_id,
    )
    db.session.commit()
    return delivery
