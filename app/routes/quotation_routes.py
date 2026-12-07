"""Vendor quotation inbox, submission, viewing, and PO conversion routes."""

from datetime import date, timedelta
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from app.forms.quotation_forms import QuotationSubmissionForm
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest, QuotationRequestVendor
from app.services.purchase_order_service import create_po_from_quotation
from app.services.quotation_service import submit_vendor_quotation
from app.utils.decorators import procurement_team_required, vendor_required
from app.utils.file_handler import save_uploaded_file
from app.utils.permissions import can_view_quotation, ensure_business_record_access, get_current_business

bp = Blueprint("quotations", __name__, url_prefix="/quotations")


@bp.route("/received")
@vendor_required
def received_requests():
    """List RFQs explicitly sent to the authenticated vendor."""
    vendor = current_user.vendor_profile
    invitations = (
        QuotationRequestVendor.query.filter_by(vendor_id=vendor.id)
        .join(QuotationRequest)
        .order_by(QuotationRequest.deadline.asc())
        .all()
    )
    existing_quotes = {
        q.request_id: q for q in Quotation.query.filter_by(vendor_id=vendor.id).all()
    }
    return render_template(
        "quotations/received_requests.html",
        vendor=vendor,
        invitations=invitations,
        existing_quotes=existing_quotes,
    )


@bp.route("/submit/<int:request_id>", methods=["GET", "POST"])
@vendor_required
def submit_quotation(request_id):
    """Allow an invited vendor to submit or revise their price quotation for an RFQ."""
    vendor = current_user.vendor_profile
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    if not rfq.is_vendor_invited(vendor.id):
        abort(403)

    existing = Quotation.query.filter_by(request_id=rfq.id, vendor_id=vendor.id).first()
    form = QuotationSubmissionForm(obj=existing)
    if request.method == "GET" and not existing:
        form.delivery_days.data = vendor.lead_time_days or 7
        form.valid_until.data = date.today() + timedelta(days=30)
        form.payment_terms.data = vendor.payment_terms or rfq.payment_terms or "Net 30"

    if form.validate_on_submit():
        line_prices = {}
        for item in rfq.items:
            line_prices[item.id] = {
                "unit_price": request.form.get(f"unit_price_{item.id}", 0),
                "lead_time_days": request.form.get(f"lead_time_{item.id}"),
                "remarks": request.form.get(f"remarks_{item.id}", ""),
            }
        attachment_path = (
            save_uploaded_file(form.attachment.data, "vendor_documents")
            if form.attachment.data
            else None
        )
        try:
            quotation = submit_vendor_quotation(
                rfq=rfq,
                vendor=vendor,
                line_prices=line_prices,
                tax_rate=form.tax_rate.data or 0.0,
                discount_amount=form.discount_amount.data or 0.0,
                shipping_cost=form.shipping_cost.data or 0.0,
                delivery_days=form.delivery_days.data,
                valid_until=form.valid_until.data,
                payment_terms=form.payment_terms.data,
                notes=form.notes.data,
                attachment_path=attachment_path,
            )
            flash(f"Quotation {quotation.quotation_number} submitted for {rfq.request_number}.", "success")
            return redirect(url_for("quotations.quotation_details", quotation_id=quotation.id))
        except (PermissionError, ValueError) as exc:
            flash(str(exc), "danger")

    existing_lines = {line.request_item_id: line for line in existing.lines} if existing else {}
    return render_template(
        "quotations/submit_quotation.html",
        rfq=rfq,
        vendor=vendor,
        form=form,
        existing=existing,
        existing_lines=existing_lines,
    )


@bp.route("/")
@login_required
def quotation_list():
    """List quotations scoped strictly to the current business or vendor."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        quotations = (
            Quotation.query.filter_by(business_id=business.id)
            .order_by(Quotation.submitted_at.desc())
            .all()
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        quotations = (
            Quotation.query.filter_by(vendor_id=current_user.vendor_profile.id)
            .order_by(Quotation.submitted_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        quotations = Quotation.query.order_by(Quotation.submitted_at.desc()).all()
    else:
        abort(403)

    return render_template("quotations/quotation_list.html", quotations=quotations)


@bp.route("/<int:quotation_id>")
@login_required
def quotation_details(quotation_id):
    """Display full line-item pricing breakdown for a quotation."""
    quotation = db.session.get(Quotation, quotation_id)
    if not quotation:
        abort(404)
    if not can_view_quotation(quotation):
        abort(403)
    return render_template("quotations/quotation_details.html", quotation=quotation)


@bp.route("/<int:quotation_id>/convert-to-po", methods=["POST"])
@procurement_team_required
def convert_to_po(quotation_id):
    """Convert an awarded quotation into a Purchase Order with one click."""
    quotation = db.session.get(Quotation, quotation_id)
    if not quotation:
        abort(404)
    ensure_business_record_access(quotation.business_id)
    if quotation.status != "selected":
        flash("Only selected/awarded quotations can be converted directly into a Purchase Order.", "warning")
        return redirect(url_for("comparison.compare_quotations", request_id=quotation.request_id))

    po = create_po_from_quotation(quotation, current_user)
    flash(f"Purchase Order {po.order_number} generated from {quotation.quotation_number}.", "success")
    return redirect(url_for("purchase_orders.order_details", order_id=po.id))
