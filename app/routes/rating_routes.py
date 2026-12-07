"""Vendor performance rating and feedback history routes."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required

from extensions import db
from app.forms.delivery_forms import VendorRatingForm
from app.models.purchase_order import PurchaseOrder
from app.models.vendor import Vendor
from app.models.vendor_rating import VendorRating
from app.services.performance_service import submit_vendor_rating
from app.utils.decorators import procurement_team_required
from app.utils.permissions import can_access_vendor_profile, get_current_business

bp = Blueprint("ratings", __name__, url_prefix="/ratings")


@bp.route("/add/<int:vendor_id>", methods=["GET", "POST"])
@procurement_team_required
def add_rating(vendor_id):
    """Submit a quality/delivery/communication rating for a vendor."""
    business = get_current_business()
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)

    form = VendorRatingForm()
    pos = PurchaseOrder.query.filter_by(business_id=business.id, vendor_id=vendor.id).order_by(PurchaseOrder.created_at.desc()).all()
    form.order_id.choices = [(0, "-- General Vendor Review --")] + [(o.id, f"{o.order_number} ({o.title})") for o in pos]

    if form.validate_on_submit():
        order_id = form.order_id.data if form.order_id.data and form.order_id.data > 0 else None
        submit_vendor_rating(
            business_id=business.id,
            vendor=vendor,
            rated_by_user=current_user,
            quality_rating=form.quality_rating.data,
            delivery_rating=form.delivery_rating.data,
            communication_rating=form.communication_rating.data,
            feedback=form.feedback.data,
            order_id=order_id,
        )
        flash(f"Performance review submitted for {vendor.business_name}.", "success")
        return redirect(url_for("vendors.vendor_performance", vendor_id=vendor.id))

    return render_template("ratings/add_rating.html", vendor=vendor, form=form, business=business)


@bp.route("/history")
@login_required
def rating_history():
    """Show rating history scoped strictly to current business, vendor, or admin."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        ratings = (
            VendorRating.query.filter_by(business_id=business.id)
            .order_by(VendorRating.created_at.desc())
            .all()
        )
    elif current_user.role == "vendor" and current_user.vendor_profile:
        ratings = (
            VendorRating.query.filter_by(vendor_id=current_user.vendor_profile.id)
            .order_by(VendorRating.created_at.desc())
            .all()
        )
    elif current_user.role == "admin":
        ratings = VendorRating.query.order_by(VendorRating.created_at.desc()).all()
    else:
        abort(403)

    return render_template("ratings/rating_history.html", ratings=ratings, vendor=None)


@bp.route("/vendor/<int:vendor_id>")
@login_required
def vendor_ratings(vendor_id):
    """Display ratings for a specific vendor scoped to the buyer's business."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    business = get_current_business()
    query = VendorRating.query.filter_by(vendor_id=vendor.id)
    if business and current_user.role in ("business_owner", "purchase_manager"):
        query = query.filter_by(business_id=business.id)
    ratings = query.order_by(VendorRating.created_at.desc()).all()
    return render_template("ratings/rating_history.html", ratings=ratings, vendor=vendor)


@bp.route("/api/summary")
@procurement_team_required
def api_summary():
    """Return JSON vendor evaluation count and average score for the current business."""
    business = get_current_business()
    reviews = VendorRating.query.filter_by(business_id=business.id).all()
    avg_score = round(sum(rev.rating for rev in reviews) / len(reviews), 2) if reviews else 0.0
    return jsonify({"business_id": business.id, "total_reviews": len(reviews), "average_rating": avg_score})
