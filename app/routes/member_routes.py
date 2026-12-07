"""Business team member invitation and role management routes."""

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user

from extensions import db
from app.forms.business_forms import BusinessMemberForm
from app.models.business_member import BusinessMember
from app.models.user import User
from app.services.notification_service import log_activity, notify_user
from app.utils.decorators import business_owner_required
from app.utils.permissions import get_current_business

bp = Blueprint("members", __name__, url_prefix="/business/members")


@bp.route("/", methods=["GET", "POST"])
@business_owner_required
def list_members():
    """View business team members and invite/add new Purchase Managers."""
    business = get_current_business()
    form = BusinessMemberForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("A user with this email address already exists on VendorBridge.", "warning")
        else:
            user = User(
                name=form.name.data.strip(),
                email=email,
                role=form.role.data,
                department=None,
                phone=(form.phone.data or "").strip() or None,
                job_title=f"{form.department.data or 'Procurement'} Team",
                is_active=True,
            ) if False else User(
                name=form.name.data.strip(),
                email=email,
                role=form.role.data,
                phone=(form.phone.data or "").strip() or None,
                job_title=(form.department.data or "Purchase Manager").strip(),
                is_active=True,
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()

            member = BusinessMember(
                business_id=business.id,
                user_id=user.id,
                role=form.role.data,
                department=(form.department.data or "Procurement").strip(),
                status="active",
                invited_by=current_user.id,
            )
            db.session.add(member)
            notify_user(
                user.id,
                title=f"Welcome to {business.business_name}",
                message=f"You were added to {business.business_name} as {user.role_label}.",
                category="system",
                link_url="/dashboard",
            )
            log_activity(
                action="business_member_added",
                entity_type="business_member",
                entity_id=member.id,
                details=f"Added {user.email} as {member.role}",
                user_id=current_user.id,
                business_id=business.id,
            )
            db.session.commit()
            flash(f"Added {user.name} ({user.role_label}) to {business.business_name}.", "success")
            return redirect(url_for("members.list_members"))

    members = (
        BusinessMember.query.filter_by(business_id=business.id)
        .order_by(BusinessMember.joined_at.desc())
        .all()
    )
    return render_template("business/business_members.html", business=business, members=members, form=form)


@bp.route("/<int:member_id>/toggle", methods=["POST"])
@business_owner_required
def toggle_member(member_id):
    """Activate or deactivate a team member belonging strictly to the current business."""
    business = get_current_business()
    member = db.session.get(BusinessMember, member_id)
    if not member:
        abort(404)
    if member.business_id != business.id:
        abort(403)
    if member.user_id == current_user.id:
        flash("You cannot deactivate your own active owner account.", "warning")
        return redirect(url_for("members.list_members"))

    member.status = "inactive" if member.status == "active" else "active"
    member.user.is_active = member.status == "active"
    log_activity(
        action="business_member_toggled",
        entity_type="business_member",
        entity_id=member.id,
        details=f"Set member {member.user.email} status to {member.status}",
        user_id=current_user.id,
        business_id=business.id,
    )
    db.session.commit()
    flash(f"Updated status for {member.user.name} to {member.status}.", "info")
    return redirect(url_for("members.list_members"))
