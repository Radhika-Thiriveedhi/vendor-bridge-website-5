"""Role-based access control decorators for VendorBridge routes."""

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user, login_required


def role_required(*roles):
    """Restrict endpoint access to authenticated users holding one of the allowed roles."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def admin_required(view_func):
    """Restrict access strictly to Platform Admin users."""
    return role_required("admin")(view_func)


def business_owner_required(view_func):
    """Restrict access strictly to Business Owner users."""
    return role_required("business_owner")(view_func)


def procurement_team_required(view_func):
    """Allow Business Owners and Purchase Managers associated with a business."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role not in ("business_owner", "purchase_manager"):
            abort(403)
        if current_user.get_active_business() is None:
            flash("Please complete your business setup to access procurement features.", "warning")
            return redirect(url_for("business.profile"))
        return view_func(*args, **kwargs)

    return wrapped


def vendor_required(view_func):
    """Allow Vendor users who have a supplier profile."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "vendor":
            abort(403)
        if current_user.vendor_profile is None:
            flash("Please complete your vendor profile first.", "warning")
            return redirect(url_for("dashboard.home"))
        return view_func(*args, **kwargs)

    return wrapped
