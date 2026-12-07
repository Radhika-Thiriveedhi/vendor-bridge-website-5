"""Role-specific dashboard routing and chart summary JSON endpoints."""

from flask import Blueprint, abort, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.models.activity_log import ActivityLog
from app.models.business import Business
from app.models.delivery import Delivery
from app.models.purchase_order import PurchaseOrder
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest, QuotationRequestVendor
from app.models.user import User
from app.models.vendor import Vendor
from app.services.report_service import get_procurement_reports
from app.utils.decorators import admin_required, role_required, vendor_required
from app.utils.permissions import get_current_business

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.route("/")
@login_required
def home():
    """Redirect authenticated user to their role-specific dashboard."""
    role_map = {
        "business_owner": "dashboard.owner_dashboard",
        "purchase_manager": "dashboard.manager_dashboard",
        "vendor": "dashboard.vendor_dashboard",
        "admin": "dashboard.admin_dashboard",
    }
    target = role_map.get(current_user.role)
    if not target:
        abort(403)
    return redirect(url_for(target))


@bp.route("/owner")
@role_required("business_owner")
def owner_dashboard():
    """Business Owner dashboard with spend KPIs, pending PO approvals, and RFQs."""
    business = get_current_business()
    if not business:
        return redirect(url_for("business.profile"))
    reports = get_procurement_reports(business.id, currency=business.currency)
    pending_approvals = (
        PurchaseOrder.query.filter_by(business_id=business.id, status="pending_approval")
        .order_by(PurchaseOrder.created_at.desc())
        .limit(8)
        .all()
    )
    open_rfqs = (
        QuotationRequest.query.filter_by(business_id=business.id, status="open")
        .order_by(QuotationRequest.deadline.asc())
        .limit(6)
        .all()
    )
    recent_deliveries = (
        Delivery.query.filter_by(business_id=business.id)
        .order_by(Delivery.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        "dashboard/owner_dashboard.html",
        business=business,
        reports=reports,
        pending_approvals=pending_approvals,
        open_rfqs=open_rfqs,
        recent_deliveries=recent_deliveries,
    )


@bp.route("/manager")
@role_required("purchase_manager", "business_owner")
def manager_dashboard():
    """Purchase Manager operational workspace for RFQs, quote comparisons, and receiving."""
    business = get_current_business()
    if not business:
        return redirect(url_for("business.profile"))
    reports = get_procurement_reports(business.id, currency=business.currency)
    open_rfqs = (
        QuotationRequest.query.filter_by(business_id=business.id)
        .order_by(QuotationRequest.created_at.desc())
        .limit(8)
        .all()
    )
    recent_orders = (
        PurchaseOrder.query.filter_by(business_id=business.id)
        .order_by(PurchaseOrder.created_at.desc())
        .limit(8)
        .all()
    )
    incoming_deliveries = (
        Delivery.query.filter(
            Delivery.business_id == business.id,
            Delivery.status.in_(["scheduled", "dispatched", "in_transit", "partially_received"]),
        )
        .order_by(Delivery.expected_delivery_date.asc())
        .limit(8)
        .all()
    )
    return render_template(
        "dashboard/manager_dashboard.html",
        business=business,
        reports=reports,
        open_rfqs=open_rfqs,
        recent_orders=recent_orders,
        incoming_deliveries=incoming_deliveries,
    )


@bp.route("/vendor")
@vendor_required
def vendor_dashboard():
    """Vendor / Supplier portal dashboard showing invited RFQs, POs, and delivery tasks."""
    vendor = current_user.vendor_profile
    invited_rfqs = (
        QuotationRequest.query.join(QuotationRequestVendor)
        .filter(QuotationRequestVendor.vendor_id == vendor.id)
        .order_by(QuotationRequest.deadline.asc())
        .all()
    )
    my_quotes = (
        Quotation.query.filter_by(vendor_id=vendor.id)
        .order_by(Quotation.submitted_at.desc())
        .limit(8)
        .all()
    )
    my_orders = (
        PurchaseOrder.query.filter(
            PurchaseOrder.vendor_id == vendor.id,
            PurchaseOrder.status != "draft",
        )
        .order_by(PurchaseOrder.created_at.desc())
        .limit(8)
        .all()
    )
    my_deliveries = (
        Delivery.query.filter_by(vendor_id=vendor.id)
        .order_by(Delivery.created_at.desc())
        .limit(8)
        .all()
    )
    total_awarded_value = round(
        sum(o.total_amount for o in my_orders if o.status not in ("rejected", "cancelled")),
        2,
    )
    return render_template(
        "dashboard/vendor_dashboard.html",
        vendor=vendor,
        invited_rfqs=invited_rfqs,
        my_quotes=my_quotes,
        my_orders=my_orders,
        my_deliveries=my_deliveries,
        total_awarded_value=total_awarded_value,
    )


@bp.route("/admin")
@admin_required
def admin_dashboard():
    """Platform Admin governance dashboard across businesses, vendors, users, and audit logs."""
    metrics = {
        "total_users": User.query.count(),
        "total_businesses": Business.query.count(),
        "active_businesses": Business.query.filter_by(status="active").count(),
        "total_vendors": Vendor.query.count(),
        "pending_vendors": Vendor.query.filter_by(status="pending").count(),
        "total_rfqs": QuotationRequest.query.count(),
        "total_pos": PurchaseOrder.query.count(),
        "total_deliveries": Delivery.query.count(),
    }
    pending_vendor_list = Vendor.query.filter_by(status="pending").order_by(Vendor.created_at.desc()).all()
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(15).all()
    return render_template(
        "dashboard/admin_dashboard.html",
        metrics=metrics,
        pending_vendors=pending_vendor_list,
        recent_logs=recent_logs,
    )


@bp.route("/api/charts")
@login_required
def api_charts():
    """Provide Chart.js datasets scoped strictly to the current user's role/business."""
    if current_user.role in ("business_owner", "purchase_manager"):
        business = get_current_business()
        if not business:
            return jsonify({"monthly_labels": [], "monthly_values": [], "vendor_names": [], "vendor_spend": []})
        reports = get_procurement_reports(business.id, currency=business.currency)
        return jsonify(
            {
                "monthly_labels": reports["monthly_labels"],
                "monthly_values": reports["monthly_values"],
                "vendor_names": [v["vendor_name"] for v in reports["vendor_breakdown"][:6]],
                "vendor_spend": [v["total_spend"] for v in reports["vendor_breakdown"][:6]],
            }
        )
    if current_user.role == "vendor" and current_user.vendor_profile:
        orders = PurchaseOrder.query.filter(
            PurchaseOrder.vendor_id == current_user.vendor_profile.id,
            PurchaseOrder.status != "draft",
        ).all()
        by_business = {}
        for o in orders:
            bname = o.business.business_name if o.business else "Buyer"
            by_business[bname] = round(by_business.get(bname, 0.0) + o.total_amount, 2)
        return jsonify(
            {
                "monthly_labels": list(by_business.keys()),
                "monthly_values": list(by_business.values()),
                "vendor_names": list(by_business.keys()),
                "vendor_spend": list(by_business.values()),
            }
        )
    return jsonify({"monthly_labels": [], "monthly_values": [], "vendor_names": [], "vendor_spend": []})
