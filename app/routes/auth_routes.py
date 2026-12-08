"""Public landing, authentication, registration, profile, and health check routes."""

from datetime import datetime, timedelta, timezone
import secrets
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from app.forms.auth_forms import (
    BusinessRegisterForm,
    ForgotPasswordForm,
    LoginForm,
    ProfileEditForm,
    VendorRegisterForm,
)
from app.models.business import Business
from app.models.business_member import BusinessMember
from app.models.purchase_order import PurchaseOrder
from app.models.quotation_request import QuotationRequest
from app.models.user import User
from app.models.vendor import Vendor
from app.services.notification_service import log_activity, notify_admins
from app.utils.file_handler import resolve_upload_path

bp = Blueprint("auth", __name__)


@bp.route("/")
def index():
    """Render public VendorBridge homepage with live platform highlights."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    stats = {
        "businesses": Business.query.filter_by(status="active").count(),
        "vendors": Vendor.query.filter_by(status="active").count(),
        "rfqs": QuotationRequest.query.count(),
        "orders": PurchaseOrder.query.count(),
    }
    return render_template("index.html", stats=stats)


@bp.route("/about")
def about():
    """Render platform workflow overview and architecture page."""
    return render_template("about.html")


@bp.route("/health")
def health():
    """Lightweight health check endpoint for monitoring and CI verification."""
    return jsonify({"status": "ok", "service": "VendorBridge"})


@bp.route("/api/stats")
def public_stats():
    """Return non-sensitive aggregate platform activity counters as JSON."""
    return jsonify({
        "active_businesses": Business.query.filter_by(status="active").count(),
        "active_vendors": Vendor.query.filter_by(status="active").count(),
        "total_rfqs": QuotationRequest.query.count(),
        "total_purchase_orders": PurchaseOrder.query.count(),
    })


@bp.route("/uploads/<path:filename>")
@login_required
def serve_upload(filename):
    """Serve authorized uploaded documents or product images safely."""
    resolved = resolve_upload_path(filename)
    if not resolved:
        abort(404)
    return send_file(resolved)


@bp.route("/auth/login", methods=["GET", "POST"])
def login():
    """Authenticate user across all four roles and route to role dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid email or password. Please verify your credentials.", "danger")
            return render_template("auth/login.html", form=form), 401
        if not user.is_active:
            flash("Your account is currently deactivated. Contact Platform Admin.", "danger")
            return render_template("auth/login.html", form=form), 403

        login_user(user)
        log_activity(
            action="user_login",
            entity_type="user",
            entity_id=user.id,
            details=f"{user.email} signed in ({user.role})",
            user_id=user.id,
            business_id=user.get_active_business().id if user.get_active_business() else None,
            ip_address=request.remote_addr,
            commit=True,
        )
        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("dashboard.home"))

    return render_template("auth/login.html", form=form)


@bp.route("/auth/register", methods=["GET", "POST"])
def register():
    """Register a new Business Owner and their isolated Business workspace."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = BusinessRegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html", form=form), 400

        user = User(
            name=form.name.data.strip(),
            email=email,
            role="business_owner",
            phone=(form.phone.data or "").strip() or None,
            job_title=(form.job_title.data or "Business Owner").strip(),
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        business = Business(
            business_name=form.business_name.data.strip(),
            industry=(form.industry.data or "").strip() or None,
            email=email,
            phone=user.phone,
            city=(form.city.data or "").strip() or None,
            country=(form.country.data or "India").strip(),
            currency=form.currency.data or "USD",
            owner_id=user.id,
            status="active",
        )
        db.session.add(business)
        db.session.flush()

        membership = BusinessMember(
            business_id=business.id,
            user_id=user.id,
            role="business_owner",
            department="Executive",
            status="active",
            invited_by=user.id,
        )
        db.session.add(membership)
        notify_admins(
            title="New Business Registered",
            message=f"{business.business_name} registered by {user.name}.",
            category="system",
            link_url="/admin/businesses",
        )
        log_activity(
            action="business_registered",
            entity_type="business",
            entity_id=business.id,
            details=f"Registered business {business.business_name}",
            user_id=user.id,
            business_id=business.id,
        )
        db.session.commit()

        login_user(user)
        flash(f"Welcome to VendorBridge, {user.name}! Your workspace for {business.business_name} is ready.", "success")
        return redirect(url_for("dashboard.home"))

    return render_template("auth/register.html", form=form)


@bp.route("/auth/vendor-register", methods=["GET", "POST"])
def vendor_register():
    """Register a new Vendor / Supplier user and supplier organization profile."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = VendorRegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/vendor_register.html", form=form), 400

        user = User(
            name=form.name.data.strip(),
            email=email,
            role="vendor",
            phone=(form.phone.data or "").strip() or None,
            job_title="Supplier Representative",
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        vendor = Vendor(
            user_id=user.id,
            business_name=form.business_name.data.strip(),
            email=email,
            phone=user.phone,
            city=(form.city.data or "").strip() or None,
            country=(form.country.data or "India").strip(),
            category_focus=(form.category_focus.data or "").strip() or None,
            payment_terms=(form.payment_terms.data or "Net 30").strip(),
            status="pending",
            is_verified=False,
        )
        db.session.add(vendor)
        db.session.flush()

        notify_admins(
            title="Vendor Registration Awaiting Approval",
            message=f"{vendor.business_name} ({email}) registered and awaits platform verification.",
            category="vendor",
            link_url="/admin/vendors",
        )
        log_activity(
            action="vendor_registered",
            entity_type="vendor",
            entity_id=vendor.id,
            details=f"Supplier self-registered: {vendor.business_name}",
            user_id=user.id,
        )
        db.session.commit()

        login_user(user)
        flash("Vendor account created! Your profile is queued for admin verification.", "success")
        return redirect(url_for("dashboard.home"))

    return render_template("auth/vendor_register.html", form=form)


@bp.route("/auth/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Handle password recovery requests cleanly."""
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            if form.new_password.data:
                user.set_password(form.new_password.data)
                user.reset_token = None
                user.reset_token_expiry = None
                db.session.commit()
                flash("Password updated successfully. You may now sign in.", "success")
                return redirect(url_for("auth.login"))
            user.reset_token = secrets.token_urlsafe(24)
            user.reset_token_expiry = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=2)
            db.session.commit()
        flash("If that email matches an account, recovery instructions have been processed.", "info")
    return render_template("auth/forgot_password.html", form=form)


@bp.route("/auth/logout")
@login_required
def logout():
    """Sign out the current user safely."""
    logout_user()
    flash("You have been signed out cleanly.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/profile")
@login_required
def profile():
    """View authenticated user profile and associated business or supplier overview."""
    business = current_user.get_active_business()
    vendor = current_user.vendor_profile
    return render_template("profile/profile.html", business=business, vendor=vendor)


@bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    """Update authenticated user personal contact details or password."""
    form = ProfileEditForm(obj=current_user)
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.phone = (form.phone.data or "").strip() or None
        current_user.job_title = (form.job_title.data or "").strip() or None

        if form.new_password.data:
            if not form.current_password.data or not current_user.check_password(form.current_password.data):
                flash("Please enter your correct current password to set a new password.", "danger")
                return render_template("profile/edit_profile.html", form=form), 400
            current_user.set_password(form.new_password.data)

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("profile/edit_profile.html", form=form)
