"""Request for Quotation (RFQ) lifecycle routes."""

from datetime import date, timedelta
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from extensions import db
from app.forms.quotation_forms import QuotationRequestForm
from app.models.product import Product
from app.models.quotation_request import QuotationRequest, QuotationRequestVendor
from app.services.quotation_service import close_quotation_request, create_quotation_request
from app.services.vendor_service import get_vendors_for_business
from app.utils.decorators import procurement_team_required
from app.utils.permissions import can_view_rfq, ensure_business_record_access, get_current_business

bp = Blueprint("rfq", __name__, url_prefix="/rfqs")


@bp.route("/")
@procurement_team_required
def request_list():
    """List RFQs created strictly by the current business."""
    business = get_current_business()
    status_filter = request.args.get("status", "").strip()
    query = QuotationRequest.query.filter_by(business_id=business.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    rfqs = query.order_by(QuotationRequest.created_at.desc()).all()
    return render_template(
        "quotations/request_list.html",
        rfqs=rfqs,
        business=business,
        status_filter=status_filter,
    )


@bp.route("/create", methods=["GET", "POST"])
@procurement_team_required
def create_request():
    """Create a new RFQ, attach products/quantities, and invite multiple vendors."""
    business = get_current_business()
    form = QuotationRequestForm()
    if request.method == "GET":
        form.deadline.data = date.today() + timedelta(days=7)
        form.required_by_date.data = date.today() + timedelta(days=21)
        form.delivery_address.data = business.address or ""

    products = Product.query.filter(
        Product.is_active.is_(True),
        or_(Product.business_id == business.id, Product.business_id.is_(None)),
    ).order_by(Product.name.asc()).all()
    vendor_rows = get_vendors_for_business(business.id)
    vendors = [r["vendor"] for r in vendor_rows if r["vendor"].status == "active"]

    if form.validate_on_submit():
        product_ids = request.form.getlist("item_product_id[]")
        item_names = request.form.getlist("item_name[]")
        quantities = request.form.getlist("item_quantity[]")
        uoms = request.form.getlist("item_uom[]")
        targets = request.form.getlist("item_target_price[]")
        descriptions = request.form.getlist("item_description[]")
        vendor_ids = [int(v) for v in request.form.getlist("vendor_ids") if v.isdigit()]

        items_data = []
        row_count = max(len(item_names), len(product_ids))
        for idx in range(row_count):
            pid = product_ids[idx] if idx < len(product_ids) and product_ids[idx] else None
            name = item_names[idx].strip() if idx < len(item_names) else ""
            if not name and not pid:
                continue
            items_data.append(
                {
                    "product_id": pid,
                    "item_name": name,
                    "quantity": quantities[idx] if idx < len(quantities) else 1,
                    "unit_of_measure": uoms[idx] if idx < len(uoms) else "pcs",
                    "target_unit_price": targets[idx] if idx < len(targets) else None,
                    "description": descriptions[idx] if idx < len(descriptions) else "",
                }
            )

        try:
            rfq = create_quotation_request(
                business_id=business.id,
                created_by_id=current_user.id,
                header_data={
                    "title": form.title.data,
                    "deadline": form.deadline.data,
                    "required_by_date": form.required_by_date.data,
                    "payment_terms": form.payment_terms.data,
                    "delivery_address": form.delivery_address.data,
                    "description": form.description.data,
                },
                items_data=items_data,
                vendor_ids=vendor_ids,
                currency=business.currency,
            )
            flash(f"Quotation Request {rfq.request_number} sent to {len(vendor_ids)} vendor(s).", "success")
            return redirect(url_for("rfq.request_details", request_id=rfq.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template(
        "quotations/create_request.html",
        form=form,
        business=business,
        products=products,
        vendors=vendors,
    )


@bp.route("/<int:request_id>")
@login_required
def request_details(request_id):
    """Display RFQ specification, invited vendor statuses, and received quotations."""
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    if not can_view_rfq(rfq):
        abort(403)

    invitations = rfq.invited_vendors.all()
    if current_user.role == "vendor" and current_user.vendor_profile:
        quotations = rfq.quotations.filter_by(vendor_id=current_user.vendor_profile.id).all()
    else:
        quotations = rfq.quotations.all()

    return render_template(
        "quotations/request_details.html",
        rfq=rfq,
        invitations=invitations,
        quotations=quotations,
    )


@bp.route("/<int:request_id>/close", methods=["POST"])
@procurement_team_required
def close_request(request_id):
    """Close an open RFQ."""
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    ensure_business_record_access(rfq.business_id)
    close_quotation_request(rfq, current_user.id)
    flash(f"Quotation Request {rfq.request_number} has been closed.", "info")
    return redirect(url_for("rfq.request_details", request_id=rfq.id))


@bp.route("/api/list")
@login_required
def api_list():
    """Return JSON summary of RFQs scoped to buyer tenant or invited vendor."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        rows = (
            QuotationRequest.query.filter_by(business_id=business.id)
            .order_by(QuotationRequest.created_at.desc())
            .all()
            if business
            else []
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        rows = (
            QuotationRequest.query.join(QuotationRequestVendor)
            .filter(QuotationRequestVendor.vendor_id == current_user.vendor_profile.id)
            .order_by(QuotationRequest.created_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        rows = QuotationRequest.query.order_by(QuotationRequest.created_at.desc()).all()
    else:
        abort(403)

    return jsonify([
        {
            "id": rfq.id,
            "request_number": rfq.request_number,
            "title": rfq.title,
            "status": rfq.status,
            "currency": rfq.currency,
        }
        for rfq in rows
    ])
