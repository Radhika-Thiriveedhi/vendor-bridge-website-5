"""Vendor performance evaluation and analytics aggregation service."""

from extensions import db
from app.models.delivery import Delivery
from app.models.purchase_order import PurchaseOrder
from app.models.vendor import Vendor
from app.models.vendor_rating import VendorRating
from app.services.notification_service import log_activity, notify_vendor
from app.utils.validators import validate_rating_score


def submit_vendor_rating(
    business_id: int,
    vendor: Vendor,
    rated_by_user,
    quality_rating: int,
    delivery_rating: int,
    communication_rating: int,
    feedback: str | None = None,
    order_id: int | None = None,
) -> VendorRating:
    """Persist a multi-dimensional vendor performance evaluation and notify the vendor."""
    q = validate_rating_score(quality_rating)
    d = validate_rating_score(delivery_rating)
    c = validate_rating_score(communication_rating)
    overall = round((q + d + c) / 3.0, 2)

    review = VendorRating(
        vendor_id=vendor.id,
        business_id=business_id,
        order_id=order_id,
        rated_by=rated_by_user.id,
        quality_rating=q,
        delivery_rating=d,
        communication_rating=c,
        rating=overall,
        feedback=(feedback or "").strip() or None,
    )
    db.session.add(review)
    notify_vendor(
        vendor,
        title=f"New Performance Rating ({overall:.1f}/5)",
        message=f"A buyer rated your recent performance {overall:.1f}/5 stars.",
        category="vendor",
        link_url=f"/vendors/{vendor.id}/performance",
    )
    log_activity(
        action="vendor_rated",
        entity_type="vendor",
        entity_id=vendor.id,
        details=f"Rated {vendor.business_name}: {overall:.2f}/5",
        user_id=rated_by_user.id,
        business_id=business_id,
    )
    db.session.commit()
    return review


def get_vendor_performance_metrics(vendor: Vendor, business_id: int | None = None) -> dict:
    """Compute quality, delivery, communication, on-time rate, and fulfillment accuracy."""
    rating_query = VendorRating.query.filter_by(vendor_id=vendor.id)
    po_query = PurchaseOrder.query.filter_by(vendor_id=vendor.id)
    dlv_query = Delivery.query.filter_by(vendor_id=vendor.id)

    if business_id is not None:
        rating_query = rating_query.filter_by(business_id=business_id)
        po_query = po_query.filter_by(business_id=business_id)
        dlv_query = dlv_query.filter_by(business_id=business_id)

    ratings = rating_query.order_by(VendorRating.created_at.desc()).all()
    orders = po_query.all()
    deliveries = dlv_query.all()

    count = len(ratings)
    avg_quality = round(sum(r.quality_rating for r in ratings) / count, 2) if count else 0.0
    avg_delivery = round(sum(r.delivery_rating for r in ratings) / count, 2) if count else 0.0
    avg_comm = round(sum(r.communication_rating for r in ratings) / count, 2) if count else 0.0
    avg_overall = round(sum(r.rating for r in ratings) / count, 2) if count else 0.0

    completed_orders = [o for o in orders if o.status not in ("draft", "rejected", "cancelled")]
    total_spend = round(sum(o.total_amount for o in completed_orders), 2)

    dated_deliveries = [d for d in deliveries if d.delivery_date and d.expected_delivery_date]
    on_time_count = sum(1 for d in dated_deliveries if d.delivery_date <= d.expected_delivery_date)
    on_time_rate = round((on_time_count / len(dated_deliveries)) * 100.0, 1) if dated_deliveries else 100.0

    total_ordered_qty = sum(item.quantity for o in completed_orders for item in o.items)
    total_received_qty = sum(item.received_quantity for o in completed_orders for item in o.items)
    fulfillment_rate = (
        round(min(100.0, (total_received_qty / total_ordered_qty) * 100.0), 1)
        if total_ordered_qty > 0
        else 0.0
    )

    issue_deliveries = sum(1 for d in deliveries if d.has_discrepancies)

    return {
        "ratings": ratings,
        "rating_count": count,
        "avg_quality": avg_quality,
        "avg_delivery": avg_delivery,
        "avg_communication": avg_comm,
        "avg_overall": avg_overall,
        "order_count": len(completed_orders),
        "total_spend": total_spend,
        "delivery_count": len(deliveries),
        "on_time_rate": on_time_rate,
        "fulfillment_rate": fulfillment_rate,
        "issue_count": issue_deliveries,
    }
