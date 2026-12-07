"""Purchase Order CRUD, approval workflow, printable view, and PDF download routes."""

from datetime import date, timedelta
from flask import Blueprint, Response, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from extensions import db
from app.forms.purchase_order_forms import PurchaseOrderDecisionForm, PurchaseOrderForm
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder
from app.services.purchase_order_service import (
    create_purchase_order,
    generate_purchase_order_pdf,
    transition_purchase_order_status,
    update_purchase_order,
)
from app.services.vendor_service import get_vendors_for_business
from app.utils.decorators import procurement_team_required
from app.utils.permissions import (
    can_approve_purchase_order,
    can_view_purchase_order,
    ensure_business_record_access,
    get_current_business,
)

bp = Blueprint("purchase_orders", __name__, url_prefix="/purchase-orders")


def _parse_po_items_from_form(form_data) -> list[dict]:
    """Extract dynamic PO line item arrays from POST payload."""
    product_ids = form_data.getlist("item_product_id[]")
    item_names = form_data.getlist("item_name[]")
    skus = form_data.getlist("item_sku[]")
    uoms = form_data.getlist("item_uom[]")
    quantities = form_data.getlist("item_quantity[]")
    unit_prices = form_data.getlist("item_unit_price[]")

    rows = []
    count = max(len(item_names), len(product_ids))
    for idx in range(count):
        pid = product_ids[idx] if idx < len(product_ids) and product_ids[idx] else None
        name = item_names[idx].strip() if idx < len(item_names) else ""
        if not name and not pid:
            continue
        rows.append(
            {
                "product_id": pid,
                "item_name": name,
                "sku": skus[idx] if idx < len(skus) else "",
                "unit_of_measure": uoms[idx] if idx < len(uoms) else "pcs",
                "quantity": quantities[idx] if idx < len(quantities) else 1,
                "unit_price": unit_prices[idx] if idx < len(unit_prices) else 0,
            }
        )
    return rows


@bp.route("/")
@login_required
def order_list():
    """List Purchase Orders strictly scoped to the current business or vendor."""
    status_filter = request.args.get("status", "").strip()
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        query = PurchaseOrder.query.filter_by(business_id=business.id)
    elif current_user.role == "vendor" and current_user.vendor_profile:
        query = PurchaseOrder.query.filter(
            PurchaseOrder.vendor_id == current_user.vendor_profile.id,
            PurchaseOrder.status != "draft",
        )
    elif current_user.role == "admin":
        query = PurchaseOrder.query
    else:
        abort(403)

    if status_filter:
        query = query.filter_by(status=status_filter)
    orders = query.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template("purchase_orders/order_list.html", orders=orders, status_filter=status_filter)


@bp.route("/create", methods=["GET", "POST"])
@procurement_team_required
def create_order():
    """Create a direct Purchase Order with line items, taxes, and discounts."""
    business = get_current_business()
    form = PurchaseOrderForm()
    vendor_rows = get_vendors_for_business(business.id)
    active_vendors = [r["vendor"] for r in vendor_rows if r["vendor"].status == "active"]
    form.vendor_id.choices = [(v.id, v.business_name) for v in active_vendors]

    products = Product.query.filter(
        Product.is_active.is_(True),
        or_(Product.business_id == business.id, Product.business_id.is_(None)),
    ).order_by(Product.name.asc()).all()

    if request.method == "GET":
        form.expected_delivery_date.data = date.today() + timedelta(days=14)
        form.shipping_address.data = business.address or ""

    if form.validate_on_submit():
        items_data = _parse_po_items_from_form(request.form)
        submit_action = request.form.get("action_mode", "submit")
        status_target = "draft" if submit_action == "draft" else (
            "approved" if current_user.role == "business_owner" and submit_action == "approve" else "pending_approval"
        )
        try:
            po = create_purchase_order(
                business_id=business.id,
                created_by_user=current_user,
                vendor_id=form.vendor_id.data,
                items_data=items_data,
                header_data={
                    "title": form.title.data,
                    "expected_delivery_date": form.expected_delivery_date.data,
                    "payment_terms": form.payment_terms.data,
                    "shipping_address": form.shipping_address.data,
                    "tax_rate": form.tax_rate.data,
                    "discount_amount": form.discount_amount.data,
                    "shipping_cost": form.shipping_cost.data,
                    "notes": form.notes.data,
                    "currency": business.currency,
                    "status": status_target,
                },
            )
            flash(f"Purchase Order {po.order_number} created ({po.status.replace('_', ' ')}).", "success")
            return redirect(url_for("purchase_orders.order_details", order_id=po.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template(
        "purchase_orders/create_order.html",
        form=form,
        business=business,
        products=products,
        vendors=active_vendors,
    )


@bp.route("/<int:order_id>")
@login_required
def order_details(order_id):
    """Display Purchase Order details, approval controls, and delivery history."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    if not can_view_purchase_order(order):
        abort(403)
    decision_form = PurchaseOrderDecisionForm()
    deliveries = order.deliveries.all()
    return render_template(
        "purchase_orders/order_details.html",
        order=order,
        deliveries=deliveries,
        decision_form=decision_form,
        can_approve=can_approve_purchase_order(),
    )


@bp.route("/<int:order_id>/edit", methods=["GET", "POST"])
@procurement_team_required
def edit_order(order_id):
    """Edit draft, pending, or rejected Purchase Orders."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    ensure_business_record_access(order.business_id)
    if order.status not in ("draft", "pending_approval", "rejected"):
        flash("Approved or dispatched Purchase Orders cannot be edited.", "warning")
        return redirect(url_for("purchase_orders.order_details", order_id=order.id))

    business = get_current_business()
    form = PurchaseOrderForm(obj=order)
    vendor_rows = get_vendors_for_business(business.id)
    form.vendor_id.choices = [(r["vendor"].id, r["vendor"].business_name) for r in vendor_rows]
    products = Product.query.filter(
        Product.is_active.is_(True),
        or_(Product.business_id == business.id, Product.business_id.is_(None)),
    ).order_by(Product.name.asc()).all()

    if form.validate_on_submit():
        items_data = _parse_po_items_from_form(request.form)
        if not items_data:
            flash("A Purchase Order requires at least one item.", "danger")
        else:
            order.vendor_id = form.vendor_id.data
            update_purchase_order(
                order,
                items_data=items_data,
                header_data={
                    "title": form.title.data,
                    "expected_delivery_date": form.expected_delivery_date.data,
                    "payment_terms": form.payment_terms.data,
                    "shipping_address": form.shipping_address.data,
                    "tax_rate": form.tax_rate.data,
                    "discount_amount": form.discount_amount.data,
                    "shipping_cost": form.shipping_cost.data,
                    "notes": form.notes.data,
                    "resubmit": request.form.get("action_mode") == "submit",
                },
                actor_user=current_user,
            )
            flash(f"Purchase Order {order.order_number} updated.", "success")
            return redirect(url_for("purchase_orders.order_details", order_id=order.id))

    return render_template(
        "purchase_orders/edit_order.html",
        form=form,
        order=order,
        products=products,
    )


@bp.route("/<int:order_id>/approve", methods=["POST"])
@procurement_team_required
def approve_order(order_id):
    """Approve a draft or pending Purchase Order (Business Owner / Admin)."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    ensure_business_record_access(order.business_id)
    if not can_approve_purchase_order():
        abort(403)
    notes = request.form.get("approval_notes", "")
    try:
        transition_purchase_order_status(order, "approved", current_user, notes=notes)
        flash(f"Purchase Order {order.order_number} approved.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("purchase_orders.order_details", order_id=order.id))


@bp.route("/<int:order_id>/reject", methods=["POST"])
@procurement_team_required
def reject_order(order_id):
    """Reject a pending Purchase Order with review notes."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    ensure_business_record_access(order.business_id)
    if not can_approve_purchase_order():
        abort(403)
    notes = request.form.get("approval_notes", "")
    try:
        transition_purchase_order_status(order, "rejected", current_user, notes=notes)
        flash(f"Purchase Order {order.order_number} marked rejected.", "warning")
    except ValueError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("purchase_orders.order_details", order_id=order.id))


@bp.route("/<int:order_id>/send", methods=["POST"])
@procurement_team_required
def send_order(order_id):
    """Issue an approved Purchase Order to the vendor."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    ensure_business_record_access(order.business_id)
    try:
        transition_purchase_order_status(order, "sent", current_user)
        flash(f"Purchase Order {order.order_number} issued to {order.vendor.business_name}.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("purchase_orders.order_details", order_id=order.id))


@bp.route("/<int:order_id>/cancel", methods=["POST"])
@procurement_team_required
def cancel_order(order_id):
    """Cancel an unreceived Purchase Order."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    ensure_business_record_access(order.business_id)
    try:
        transition_purchase_order_status(order, "cancelled", current_user)
        flash(f"Purchase Order {order.order_number} cancelled.", "info")
    except ValueError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("purchase_orders.order_details", order_id=order.id))


@bp.route("/<int:order_id>/print")
@login_required
def order_print(order_id):
    """Render clean printable Purchase Order HTML layout."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    if not can_view_purchase_order(order):
        abort(403)
    return render_template("purchase_orders/order_print.html", order=order)


@bp.route("/<int:order_id>/pdf")
@login_required
def order_pdf(order_id):
    """Download formatted PDF Purchase Order."""
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        abort(404)
    if not can_view_purchase_order(order):
        abort(403)
    pdf_bytes = generate_purchase_order_pdf(order)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{order.order_number}.pdf"'},
    )


@bp.route("/api/list")
@login_required
def api_list():
    """Return accessible Purchase Orders as JSON with status and fulfillment percentage."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        orders = (
            PurchaseOrder.query.filter_by(business_id=business.id)
            .order_by(PurchaseOrder.created_at.desc())
            .all()
            if business
            else []
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        orders = (
            PurchaseOrder.query.filter_by(vendor_id=current_user.vendor_profile.id)
            .filter(PurchaseOrder.status != "draft")
            .order_by(PurchaseOrder.created_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        orders = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all()
    else:
        abort(403)

    return jsonify([
        {
            "id": o.id,
            "order_number": o.order_number,
            "title": o.title,
            "status": o.status,
            "total_amount": o.total_amount,
            "fulfillment_percentage": o.fulfillment_percentage,
        }
        for o in orders
    ])
