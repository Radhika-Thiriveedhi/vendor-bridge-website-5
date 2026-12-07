"""Vendor directory, supplier onboarding, contacts, products, and history routes."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from app.forms.vendor_forms import VendorContactForm, VendorForm
from app.models.product import Product, VendorProduct
from app.models.vendor import BusinessVendor, Vendor
from app.models.vendor_contact import VendorContact
from app.services.notification_service import log_activity
from app.services.performance_service import get_vendor_performance_metrics
from app.services.vendor_service import (
    create_vendor_for_business,
    ensure_business_vendor_link,
    get_vendor_business_history,
    get_vendors_for_business,
)
from app.utils.decorators import procurement_team_required
from app.utils.file_handler import save_uploaded_file
from app.utils.permissions import can_access_vendor_profile, get_current_business
from app.utils.validators import safe_float, safe_int

bp = Blueprint("vendors", __name__, url_prefix="/vendors")


@bp.route("/")
@procurement_team_required
def vendor_list():
    """List vendors linked to the business and verified platform vendors."""
    business = get_current_business()
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    category = request.args.get("category", "").strip()

    vendor_rows = get_vendors_for_business(
        business.id,
        search=search or None,
        status=status or None,
        category=category or None,
    )
    return render_template(
        "vendors/vendor_list.html",
        business=business,
        vendor_rows=vendor_rows,
        search=search,
        status=status,
        category=category,
    )


@bp.route("/add", methods=["GET", "POST"])
@procurement_team_required
def add_vendor():
    """Create a new supplier profile and attach it to the current business."""
    business = get_current_business()
    form = VendorForm()
    if form.validate_on_submit():
        doc_path = save_uploaded_file(form.document.data, "vendor_documents") if form.document.data else None
        vendor = create_vendor_for_business(
            business_id=business.id,
            user_id=current_user.id,
            data={
                "business_name": form.business_name.data,
                "registration_number": form.registration_number.data,
                "tax_id": form.tax_id.data,
                "email": form.email.data,
                "phone": form.phone.data,
                "website": form.website.data,
                "address": form.address.data,
                "city": form.city.data,
                "country": form.country.data,
                "category_focus": form.category_focus.data,
                "payment_terms": form.payment_terms.data,
                "lead_time_days": form.lead_time_days.data,
                "description": form.description.data,
                "status": form.status.data,
                "is_preferred": form.is_preferred.data,
            },
            document_path=doc_path,
            contact_data={
                "name": form.contact_name.data,
                "designation": form.contact_designation.data,
                "phone": form.contact_phone.data,
            },
        )
        flash(f"Supplier '{vendor.business_name}' added to your vendor roster.", "success")
        return redirect(url_for("vendors.vendor_details", vendor_id=vendor.id))

    return render_template("vendors/add_vendor.html", form=form, business=business)


@bp.route("/<int:vendor_id>")
@login_required
def vendor_details(vendor_id):
    """View vendor details, contacts, and business-scoped procurement history."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)

    business = get_current_business()
    history = get_vendor_business_history(business.id, vendor.id) if business else None
    link = (
        BusinessVendor.query.filter_by(business_id=business.id, vendor_id=vendor.id).first()
        if business
        else None
    )
    contacts = vendor.contacts.order_by(VendorContact.is_primary.desc(), VendorContact.id.asc()).all()
    contact_form = VendorContactForm()
    return render_template(
        "vendors/vendor_details.html",
        vendor=vendor,
        business=business,
        link=link,
        history=history,
        contacts=contacts,
        contact_form=contact_form,
    )


@bp.route("/<int:vendor_id>/edit", methods=["GET", "POST"])
@login_required
def edit_vendor(vendor_id):
    """Edit vendor details (allowed for owning vendor user, creating business, or admin)."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)

    business = get_current_business()
    allowed = (
        current_user.role == "admin"
        or (current_user.role == "vendor" and current_user.vendor_profile and current_user.vendor_profile.id == vendor.id)
        or (business is not None and vendor.created_by_business_id == business.id)
    )
    if not allowed:
        abort(403)

    form = VendorForm(obj=vendor)
    if form.validate_on_submit():
        vendor.business_name = form.business_name.data.strip()
        vendor.registration_number = (form.registration_number.data or "").strip() or None
        vendor.tax_id = (form.tax_id.data or "").strip() or None
        vendor.email = form.email.data.strip().lower()
        vendor.phone = (form.phone.data or "").strip() or None
        vendor.website = (form.website.data or "").strip() or None
        vendor.address = (form.address.data or "").strip() or None
        vendor.city = (form.city.data or "").strip() or None
        vendor.country = (form.country.data or "").strip() or None
        vendor.category_focus = (form.category_focus.data or "").strip() or None
        vendor.payment_terms = (form.payment_terms.data or "Net 30").strip()
        vendor.lead_time_days = form.lead_time_days.data or 7
        vendor.description = (form.description.data or "").strip() or None
        if current_user.role != "vendor":
            vendor.status = form.status.data

        if form.document.data:
            saved = save_uploaded_file(form.document.data, "vendor_documents")
            if saved:
                vendor.document_path = saved

        if business:
            link = ensure_business_vendor_link(business.id, vendor.id)
            link.is_preferred = bool(form.is_preferred.data)

        log_activity(
            action="vendor_updated",
            entity_type="vendor",
            entity_id=vendor.id,
            details=f"Updated supplier profile {vendor.business_name}",
            user_id=current_user.id,
            business_id=business.id if business else None,
        )
        db.session.commit()
        flash("Vendor profile updated.", "success")
        return redirect(url_for("vendors.vendor_details", vendor_id=vendor.id))

    return render_template("vendors/edit_vendor.html", form=form, vendor=vendor)


@bp.route("/<int:vendor_id>/toggle-status", methods=["POST"])
@procurement_team_required
def toggle_status(vendor_id):
    """Activate or deactivate a business-owned vendor or toggle business relationship status."""
    business = get_current_business()
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)

    if vendor.created_by_business_id == business.id:
        vendor.status = "inactive" if vendor.status == "active" else "active"
    link = ensure_business_vendor_link(business.id, vendor.id)
    link.relationship_status = "inactive" if link.relationship_status == "active" else "active"
    db.session.commit()
    flash(f"Updated relationship status for {vendor.business_name}.", "info")
    return redirect(url_for("vendors.vendor_details", vendor_id=vendor.id))


@bp.route("/<int:vendor_id>/link", methods=["POST"])
@procurement_team_required
def link_vendor(vendor_id):
    """Add an approved marketplace vendor to the current business roster."""
    business = get_current_business()
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    ensure_business_vendor_link(business.id, vendor.id)
    flash(f"{vendor.business_name} linked to {business.business_name}.", "success")
    return redirect(url_for("vendors.vendor_details", vendor_id=vendor.id))


@bp.route("/<int:vendor_id>/contacts/add", methods=["POST"])
@login_required
def add_contact(vendor_id):
    """Attach an additional contact person to a vendor profile."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    form = VendorContactForm()
    if form.validate_on_submit():
        contact = VendorContact(
            vendor_id=vendor.id,
            name=form.name.data.strip(),
            designation=(form.designation.data or "").strip() or None,
            email=(form.email.data or "").strip() or None,
            phone=(form.phone.data or "").strip() or None,
            is_primary=bool(form.is_primary.data),
        )
        db.session.add(contact)
        db.session.commit()
        flash("Vendor contact added.", "success")
    return redirect(url_for("vendors.vendor_details", vendor_id=vendor.id))


@bp.route("/<int:vendor_id>/products", methods=["GET", "POST"])
@login_required
def vendor_products(vendor_id):
    """Manage products supplied by this vendor across catalog items."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    business = get_current_business()

    if request.method == "POST":
        product_id = safe_int(request.form.get("product_id"))
        product = db.session.get(Product, product_id)
        if product and (
            current_user.role == "vendor"
            or (business and (product.business_id in (None, business.id)))
        ):
            vp = VendorProduct.query.filter_by(vendor_id=vendor.id, product_id=product.id).first()
            if not vp:
                vp = VendorProduct(vendor_id=vendor.id, product_id=product.id)
                db.session.add(vp)
            vp.vendor_sku = (request.form.get("vendor_sku") or product.sku).strip()
            vp.unit_price = safe_float(request.form.get("unit_price"), default=product.reference_price, minimum=0.0)
            vp.lead_time_days = safe_int(request.form.get("lead_time_days"), default=vendor.lead_time_days, minimum=1)
            vp.is_available = True
            db.session.commit()
            flash(f"Associated {product.name} with {vendor.business_name}.", "success")
        return redirect(url_for("vendors.vendor_products", vendor_id=vendor.id))

    linked_products = VendorProduct.query.filter_by(vendor_id=vendor.id).all()
    if business:
        available_products = Product.query.filter(
            (Product.business_id == business.id) | (Product.business_id.is_(None))
        ).order_by(Product.name.asc()).all()
    else:
        available_products = Product.query.filter_by(is_active=True).order_by(Product.name.asc()).all()

    return render_template(
        "vendors/vendor_products.html",
        vendor=vendor,
        linked_products=linked_products,
        available_products=available_products,
    )


@bp.route("/<int:vendor_id>/performance")
@login_required
def vendor_performance(vendor_id):
    """View vendor scorecard, quality/delivery/communication breakdown, and rating history."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    business = get_current_business()
    scope_business_id = business.id if business and current_user.role in ("business_owner", "purchase_manager") else None
    metrics = get_vendor_performance_metrics(vendor, business_id=scope_business_id)
    return render_template(
        "vendors/vendor_performance.html",
        vendor=vendor,
        business=business,
        metrics=metrics,
    )


@bp.route("/api/list")
@procurement_team_required
def api_list():
    """Return JSON list of accessible active vendors for the current business."""
    business = get_current_business()
    rows = get_vendors_for_business(business.id)
    return jsonify(
        [
            {
                "id": r["vendor"].id,
                "business_name": r["vendor"].business_name,
                "email": r["vendor"].email,
                "category_focus": r["vendor"].category_focus,
                "status": r["vendor"].status,
                "average_rating": r["average_rating"],
            }
            for r in rows
        ]
    )
