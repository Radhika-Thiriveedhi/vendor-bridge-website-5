"""Centralized business-isolation and role permission verification helpers."""

from flask import abort
from flask_login import current_user

from app.models.vendor import BusinessVendor, Vendor
from extensions import db


def get_current_business(user=None):
    """Return the active Business for an owner or purchase manager, else None."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return None
    return target.get_active_business()


def is_business_member(user, business_id: int) -> bool:
    """Return True if user owns or actively belongs to the given business."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if user.role == "admin":
        return True
    business = user.get_active_business()
    return business is not None and business.id == business_id


def ensure_business_record_access(record_business_id: int, user=None) -> None:
    """Abort with 403 if the current user's business does not own the record."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        abort(403)
    if target.role == "admin":
        return
    business = get_current_business(target)
    if not business or business.id != record_business_id:
        abort(403)


def _can_party_access(entity_business_id: int, vendor_predicate, user=None) -> bool:
    """Evaluate buyer-tenant or vendor-specific access uniformly for procurement entities."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return business is not None and entity_business_id == business.id
    if target.role == "vendor" and target.vendor_profile:
        return bool(vendor_predicate(target.vendor_profile))
    return False


def can_view_rfq(rfq, user=None) -> bool:
    """Enforce business isolation and explicit vendor invitation checks for RFQs."""
    return _can_party_access(rfq.business_id, lambda v: rfq.is_vendor_invited(v.id), user)


def can_view_quotation(quotation, user=None) -> bool:
    """Enforce that only the owning business, submitting vendor, or admin can view a quote."""
    return _can_party_access(quotation.business_id, lambda v: quotation.vendor_id == v.id, user)


def can_view_purchase_order(order, user=None) -> bool:
    """Enforce that only the owning business, assigned vendor, or admin can view a PO."""
    return _can_party_access(order.business_id, lambda v: order.vendor_id == v.id and order.status != "draft", user)


def can_view_delivery(delivery, user=None) -> bool:
    """Enforce delivery visibility between the buyer business, assigned vendor, and admin."""
    return _can_party_access(delivery.business_id, lambda v: delivery.vendor_id == v.id, user)


def can_access_vendor_profile(vendor, user=None) -> bool:
    """Check whether a user can view a vendor profile."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role == "vendor" and target.vendor_profile:
        return target.vendor_profile.id == vendor.id
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        if not business:
            return False
        if vendor.created_by_business_id == business.id or (vendor.is_verified and vendor.status == "active"):
            return True
        return BusinessVendor.query.filter_by(business_id=business.id, vendor_id=vendor.id).first() is not None
    return False


def get_accessible_vendor_or_404(vendor_id: int) -> tuple[Vendor, object]:
    """Fetch vendor by ID or abort 404/403 based on caller access."""
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        abort(404)
    if not can_access_vendor_profile(vendor):
        abort(403)
    return vendor, get_current_business()


def query_role_scoped_records(model_cls, vendor_filter_fn=None, extra_vendor_clause=None, user=None):
    """Fetch model rows scoped by buyer business, vendor predicate, or admin role."""
    target = user or current_user
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return (
            model_cls.query.filter_by(business_id=business.id)
            .order_by(model_cls.created_at.desc())
            .all()
            if business
            else []
        )
    if target.role == "vendor" and target.vendor_profile:
        if vendor_filter_fn is not None:
            return vendor_filter_fn(target.vendor_profile)
        q = model_cls.query.filter_by(vendor_id=target.vendor_profile.id)
        if extra_vendor_clause is not None:
            q = q.filter(extra_vendor_clause)
        return q.order_by(model_cls.created_at.desc()).all()
    if target.role == "admin":
        return model_cls.query.order_by(model_cls.created_at.desc()).all()
    abort(403)


def can_approve_purchase_order(user=None) -> bool:
    """Business Owners (and Admin) approve or reject Purchase Orders."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    return target.role in ("business_owner", "admin")


def can_edit_purchase_order(order, user=None) -> bool:
    """Allow procurement team of the owning business to edit draft or rejected orders."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role not in ("business_owner", "purchase_manager", "admin"):
        return False
    if order.status not in ("draft", "rejected"):
        return False
    if target.role == "admin":
        return True
    business = get_current_business(target)
    return business is not None and order.business_id == business.id
