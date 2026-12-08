"""Business organization profile and settings routes."""

from flask import Blueprint, flash, jsonify, redirect, render_template, url_for
from flask_login import current_user

from extensions import db
from app.forms.business_forms import BusinessEditForm
from app.models.business_member import BusinessMember
from app.services.notification_service import log_activity
from app.utils.decorators import business_owner_required, procurement_team_required
from app.utils.file_handler import save_uploaded_file
from app.utils.permissions import get_current_business

bp = Blueprint("business", __name__, url_prefix="/business")


@bp.route("/")
@procurement_team_required
def profile():
    """Display the authenticated user's Business organization details."""
    business = get_current_business()
    members = BusinessMember.query.filter_by(business_id=business.id).all()
    return render_template("business/business_profile.html", business=business, members=members)


@bp.route("/edit", methods=["GET", "POST"])
@business_owner_required
def edit():
    """Allow Business Owner to update company profile, currency, and compliance docs."""
    business = get_current_business()
    form = BusinessEditForm(obj=business)
    if form.validate_on_submit():
        business.business_name = form.business_name.data.strip()
        business.legal_name = (form.legal_name.data or "").strip() or None
        business.registration_number = (form.registration_number.data or "").strip() or None
        business.tax_id = (form.tax_id.data or "").strip() or None
        business.industry = (form.industry.data or "").strip() or None
        business.email = form.email.data.strip().lower()
        business.phone = (form.phone.data or "").strip() or None
        business.website = (form.website.data or "").strip() or None
        business.address = (form.address.data or "").strip() or None
        business.city = (form.city.data or "").strip() or None
        business.country = (form.country.data or "").strip() or None
        business.currency = form.currency.data or "USD"

        if form.document.data:
            saved = save_uploaded_file(form.document.data, "business_documents")
            if saved:
                business.document_path = saved

        log_activity(
            action="business_updated",
            entity_type="business",
            entity_id=business.id,
            details=f"Updated business profile for {business.business_name}",
            user_id=current_user.id,
            business_id=business.id,
        )
        db.session.commit()
        flash("Business profile updated successfully.", "success")
        return redirect(url_for("business.profile"))

    return render_template("business/edit_business.html", form=form, business=business)


@bp.route("/api/members")
@business_owner_required
def api_members():
    """Return business team roster as JSON strictly for the Business Owner."""
    business = get_current_business()
    members = BusinessMember.query.filter_by(business_id=business.id).order_by(BusinessMember.joined_at.desc()).all()
    return jsonify([
        {
            "id": m.id,
            "name": m.user.name if m.user else None,
            "email": m.user.email if m.user else None,
            "role": m.role,
            "status": m.status,
        }
        for m in members
    ])
