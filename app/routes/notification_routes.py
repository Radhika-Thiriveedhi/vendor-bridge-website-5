"""In-app notification inbox, read-state updates, and unread count JSON API."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required

from extensions import db
from app.models.notification import Notification
from app.services.notification_service import mark_all_notifications_read

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.route("/")
@login_required
def notification_list():
    """Display notifications strictly belonging to the current user."""
    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return render_template("notifications/notification_list.html", notifications=items)


@bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_read(notification_id):
    """Mark a single notification as read and navigate to its target if available."""
    notif = db.session.get(Notification, notification_id)
    if not notif:
        abort(404)
    if notif.user_id != current_user.id:
        abort(403)
    notif.is_read = True
    db.session.commit()
    if notif.link_url and notif.link_url.startswith("/"):
        return redirect(notif.link_url)
    return redirect(url_for("notifications.notification_list"))


@bp.route("/mark-all-read", methods=["POST"])
@login_required
def mark_all_read():
    """Mark all unread notifications for the current user as read."""
    mark_all_notifications_read(current_user.id)
    flash("All notifications marked as read.", "info")
    return redirect(url_for("notifications.notification_list"))


@bp.route("/count")
@login_required
def unread_count():
    """Return unread notification count as JSON for topbar badge polling."""
    return jsonify({"unread_count": current_user.unread_notification_count})
