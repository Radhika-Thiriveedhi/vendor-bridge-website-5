"""Platform Admin console routes for businesses, users, vendor approvals, and audit logs."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from app.models.activity_log import ActivityLog
from app.models.business import Business
from app.models.purchase_order import PurchaseOrder
from app.models.quotation_request import QuotationRequest
from app.models.user import User
from app.models.vendor import Vendor
from app.services.notification_service import log_activity, notify_user, notify_vendor
from app.utils.decorators import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users")
@admin_required
def users():
    """Manage all registered platform users across roles."""
    role_filter = request.args.get("role", "").strip()
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)
    user_list = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=user_list, role_filter=role_filter)


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    """Activate or deactivate a platform user account."""
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    if user.id == current_user.id:
        flash("You cannot deactivate your own active admin account.", "warning")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    log_activity(
        action="admin_user_toggled",
        entity_type="user",
        entity_id=user.id,
        details=f"Admin set {user.email} active={user.is_active}",
        user_id=current_user.id,
    )
    db.session.commit()
    flash(f"User {user.email} is now {'active' if user.is_active else 'inactive'}.", "info")
    return redirect(url_for("admin.users"))


@bp.route("/businesses")
@admin_required
def businesses():
    """Manage registered buyer organizations."""
    business_list = Business.query.order_by(Business.created_at.desc()).all()
    return render_template("admin/businesses.html", businesses=business_list)


@bp.route("/businesses/<int:business_id>/status", methods=["POST"])
@admin_required
def update_business_status(business_id):
    """Activate or suspend a registered business organization."""
    business = db.session.get(Business, business_id)
    if not business:
        abort(404)
    new_status = request.form.get("status", "").strip()
    if new_status not in ("active", "suspended", "pending"):
        new_status = "suspended" if business.status == "active" else "active"
    business.status = new_status
    notify_user(
        business.owner_id,
        title=f"Business Status Updated: {new_status.title()}",
        message=f"Platform Admin set {business.business_name} status to {new_status}.",
        category="system",
        link_url="/business/",
    )
    log_activity(
        action="admin_business_status",
        entity_type="business",
        entity_id=business.id,
        details=f"Set {business.business_name} status to {new_status}",
        user_id=current_user.id,
        business_id=business.id,
    )
    db.session.commit()
    flash(f"Updated {business.business_name} status to {new_status}.", "success")
    return redirect(url_for("admin.businesses"))


@bp.route("/vendors")
@admin_required
def vendors():
    """Manage vendor onboarding approvals and verification state."""
    status_filter = request.args.get("status", "").strip()
    query = Vendor.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    vendor_list = query.order_by(Vendor.created_at.desc()).all()
    return render_template("admin/vendors.html", vendors=vendor_list, status_filter=status_filter)


@bp.route("/vendors/<int:vendor_id>/approve", methods=["POST"])
@admin_required
def approve_vendor(vendor_id):
    """Approve and verify a pending vendor registration."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    vendor.status = "active"
    vendor.is_verified = True
    notify_vendor(
        vendor,
        title="Vendor Profile Verified & Approved",
        message="Your VendorBridge supplier profile is verified and visible to buyer organizations.",
        category="vendor",
        link_url="/dashboard/vendor",
    )
    log_activity(
        action="admin_vendor_approved",
        entity_type="vendor",
        entity_id=vendor.id,
        details=f"Approved & verified vendor {vendor.business_name}",
        user_id=current_user.id,
    )
    db.session.commit()
    flash(f"Approved and verified {vendor.business_name}.", "success")
    return redirect(url_for("admin.vendors"))


@bp.route("/vendors/<int:vendor_id>/toggle", methods=["POST"])
@admin_required
def toggle_vendor(vendor_id):
    """Activate or suspend a vendor account platform-wide."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    vendor.status = "suspended" if vendor.status == "active" else "active"
    log_activity(
        action="admin_vendor_toggled",
        entity_type="vendor",
        entity_id=vendor.id,
        details=f"Set vendor {vendor.business_name} status to {vendor.status}",
        user_id=current_user.id,
    )
    db.session.commit()
    flash(f"Updated {vendor.business_name} status to {vendor.status}.", "info")
    return redirect(url_for("admin.vendors"))


@bp.route("/activity-logs")
@admin_required
def activity_logs():
    """Inspect platform-wide procurement and security audit events."""
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(200).all()
    return render_template("admin/activity_logs.html", logs=logs)


@bp.route("/api/summary")
@admin_required
def api_summary():
    """Return platform-wide admin metrics JSON."""
    return jsonify(
        {
            "users": User.query.count(),
            "businesses": Business.query.count(),
            "vendors": Vendor.query.count(),
            "pending_vendors": Vendor.query.filter_by(status="pending").count(),
            "rfqs": QuotationRequest.query.count(),
            "purchase_orders": PurchaseOrder.query.count(),
        }
    )
