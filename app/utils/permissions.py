"""Centralized business-isolation and role permission verification helpers."""

from flask import abort
from flask_login import current_user

from app.models.vendor import BusinessVendor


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


def can_view_rfq(rfq, user=None) -> bool:
    """Enforce business isolation and explicit vendor invitation checks for RFQs."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return business is not None and rfq.business_id == business.id
    if target.role == "vendor" and target.vendor_profile:
        return rfq.is_vendor_invited(target.vendor_profile.id)
    return False


def can_view_quotation(quotation, user=None) -> bool:
    """Enforce that only the owning business, submitting vendor, or admin can view a quote."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return business is not None and quotation.business_id == business.id
    if target.role == "vendor" and target.vendor_profile:
        return quotation.vendor_id == target.vendor_profile.id
    return False


def can_view_purchase_order(order, user=None) -> bool:
    """Enforce that only the owning business, assigned vendor, or admin can view a PO."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return business is not None and order.business_id == business.id
    if target.role == "vendor" and target.vendor_profile:
        return order.vendor_id == target.vendor_profile.id and order.status != "draft"
    return False


def can_view_delivery(delivery, user=None) -> bool:
    """Enforce delivery visibility between the buyer business, assigned vendor, and admin."""
    target = user or current_user
    if not target or not getattr(target, "is_authenticated", False):
        return False
    if target.role == "admin":
        return True
    if target.role in ("business_owner", "purchase_manager"):
        business = get_current_business(target)
        return business is not None and delivery.business_id == business.id
    if target.role == "vendor" and target.vendor_profile:
        return delivery.vendor_id == target.vendor_profile.id
    return False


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
        if vendor.created_by_business_id == business.id:
            return True
        if vendor.is_verified and vendor.status == "active":
            return True
        link = BusinessVendor.query.filter_by(business_id=business.id, vendor_id=vendor.id).first()
        return link is not None
    return False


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
