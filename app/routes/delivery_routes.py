"""Delivery tracking, vendor dispatch updates, and buyer goods receiving routes."""

from datetime import date
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from app.forms.delivery_forms import DispatchForm, GoodsReceiptForm
from app.models.delivery import Delivery
from app.models.purchase_order import PurchaseOrder
from app.services.delivery_service import (
    create_dispatch_for_order,
    record_goods_receipt,
    update_delivery_transit_status,
)
from app.utils.decorators import procurement_team_required
from app.utils.permissions import can_view_delivery, can_view_purchase_order, ensure_business_record_access, get_current_business

bp = Blueprint("deliveries", __name__, url_prefix="/deliveries")


@bp.route("/")
@login_required
def delivery_list():
    """List deliveries scoped strictly to the current business or vendor."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        deliveries = (
            Delivery.query.filter_by(business_id=business.id)
            .order_by(Delivery.created_at.desc())
            .all()
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        deliveries = (
            Delivery.query.filter_by(vendor_id=current_user.vendor_profile.id)
            .order_by(Delivery.created_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        deliveries = Delivery.query.order_by(Delivery.created_at.desc()).all()
    else:
        abort(403)
    return render_template("deliveries/delivery_list.html", deliveries=deliveries)


@bp.route("/dispatch/<int:order_id>", methods=["GET", "POST"])
@login_required
def dispatch_order(order_id):
    """Create a dispatch record for an approved or issued PO (Vendor or Procurement Team)."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    if not can_view_purchase_order(order):
        abort(403)

    form = DispatchForm()
    if request.method == "GET":
        form.dispatch_date.data = date.today()
        form.expected_delivery_date.data = order.expected_delivery_date

    if form.validate_on_submit():
        dispatched_quantities = {}
        for po_item in order.items:
            raw_val = request.form.get(f"dispatch_qty_{po_item.id}")
            if raw_val is not None:
                dispatched_quantities[po_item.id] = raw_val
        try:
            delivery = create_dispatch_for_order(
                order=order,
                actor_user=current_user,
                data={
                    "dispatch_date": form.dispatch_date.data,
                    "expected_delivery_date": form.expected_delivery_date.data,
                    "carrier_name": form.carrier_name.data,
                    "tracking_number": form.tracking_number.data,
                    "status": form.status.data,
                    "dispatch_notes": form.dispatch_notes.data,
                    "dispatched_quantities": dispatched_quantities,
                },
            )
            flash(f"Dispatch {delivery.delivery_number} recorded for {order.order_number}.", "success")
            return redirect(url_for("deliveries.delivery_details", delivery_id=delivery.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template("deliveries/update_delivery.html", form=form, order=order, delivery=None)


@bp.route("/<int:delivery_id>")
@login_required
def delivery_details(delivery_id):
    """Display shipment tracking details and received/damaged/missing item breakdown."""
    delivery = db.session.get(Delivery, delivery_id)
    if not delivery:
        abort(404)
    if not can_view_delivery(delivery):
        abort(403)
    return render_template("deliveries/delivery_details.html", delivery=delivery)


@bp.route("/<int:delivery_id>/update", methods=["GET", "POST"])
@login_required
def update_delivery(delivery_id):
    """Allow assigned vendor (or admin/buyer) to update carrier, tracking, and transit status."""
    delivery = db.session.get(Delivery, delivery_id)
    if not delivery:
        abort(404)
    if not can_view_delivery(delivery):
        abort(403)

    form = DispatchForm(obj=delivery)
    if form.validate_on_submit():
        update_delivery_transit_status(
            delivery,
            actor_user=current_user,
            data={
                "dispatch_date": form.dispatch_date.data,
                "expected_delivery_date": form.expected_delivery_date.data,
                "carrier_name": form.carrier_name.data,
                "tracking_number": form.tracking_number.data,
                "status": form.status.data,
                "dispatch_notes": form.dispatch_notes.data,
            },
        )
        flash(f"Delivery {delivery.delivery_number} updated.", "success")
        return redirect(url_for("deliveries.delivery_details", delivery_id=delivery.id))

    return render_template(
        "deliveries/update_delivery.html",
        form=form,
        order=delivery.order,
        delivery=delivery,
    )


@bp.route("/<int:delivery_id>/receive", methods=["GET", "POST"])
@procurement_team_required
def receive_items(delivery_id):
    """Buyer receiving dock workflow: record received, damaged, and missing quantities."""
    delivery = db.session.get(Delivery, delivery_id)
    if not delivery:
        abort(404)
    ensure_business_record_access(delivery.business_id)

    form = GoodsReceiptForm(obj=delivery)
    if request.method == "GET" and not delivery.delivery_date:
        form.delivery_date.data = date.today()

    if form.validate_on_submit():
        item_receipts = {}
        for d_item in delivery.items:
            item_receipts[d_item.id] = {
                "received_quantity": request.form.get(f"received_{d_item.id}", d_item.dispatched_quantity),
                "damaged_quantity": request.form.get(f"damaged_{d_item.id}", 0),
                "missing_quantity": request.form.get(f"missing_{d_item.id}", 0),
                "remarks": request.form.get(f"remarks_{d_item.id}", ""),
            }
        record_goods_receipt(
            delivery=delivery,
            receiver_user=current_user,
            item_receipts=item_receipts,
            delivery_date=form.delivery_date.data,
            receiving_notes=form.receiving_notes.data,
            close_order=bool(form.close_order.data),
        )
        flash(f"Goods receipt recorded for {delivery.delivery_number}.", "success")
        return redirect(url_for("deliveries.delivery_details", delivery_id=delivery.id))

    return render_template("deliveries/received_items.html", delivery=delivery, form=form)


@bp.route("/api/list")
@login_required
def api_list():
    """Return JSON list of shipments scoped strictly to buyer business or assigned vendor."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        rows = (
            Delivery.query.filter_by(business_id=business.id)
            .order_by(Delivery.created_at.desc())
            .all()
            if business
            else []
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        rows = (
            Delivery.query.filter_by(vendor_id=current_user.vendor_profile.id)
            .order_by(Delivery.created_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        rows = Delivery.query.order_by(Delivery.created_at.desc()).all()
    else:
        abort(403)

    return jsonify([
        {
            "id": d.id,
            "delivery_number": d.delivery_number,
            "status": d.status,
            "carrier_name": d.carrier_name,
            "has_discrepancies": d.has_discrepancies,
        }
        for d in rows
    ])
