"""Notification dispatch and activity audit logging service."""

from extensions import db
from app.models.activity_log import ActivityLog
from app.models.business import Business
from app.models.business_member import BusinessMember
from app.models.notification import Notification
from app.models.user import User


def notify_user(
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    link_url: str | None = None,
    commit: bool = False,
) -> Notification | None:
    """Create an in-app notification for a specific user."""
    if not user_id:
        return None
    notif = Notification(
        user_id=user_id,
        title=title[:160],
        message=message,
        category=category,
        link_url=link_url,
    )
    db.session.add(notif)
    if commit:
        db.session.commit()
    return notif


def notify_business_team(
    business_id: int,
    title: str,
    message: str,
    category: str = "system",
    link_url: str | None = None,
    exclude_user_id: int | None = None,
) -> list[Notification]:
    """Notify the business owner and active purchase managers of a business."""
    recipient_ids: set[int] = set()
    business = db.session.get(Business, business_id)
    if business and business.owner_id:
        recipient_ids.add(business.owner_id)

    members = BusinessMember.query.filter_by(business_id=business_id, status="active").all()
    for member in members:
        recipient_ids.add(member.user_id)

    if exclude_user_id in recipient_ids:
        recipient_ids.remove(exclude_user_id)

    created = []
    for uid in recipient_ids:
        notif = notify_user(uid, title, message, category=category, link_url=link_url)
        if notif:
            created.append(notif)
    return created


def notify_vendor(
    vendor,
    title: str,
    message: str,
    category: str = "system",
    link_url: str | None = None,
) -> Notification | None:
    """Notify a vendor's linked user account if present."""
    if not vendor or not vendor.user_id:
        return None
    return notify_user(vendor.user_id, title, message, category=category, link_url=link_url)


def notify_admins(
    title: str,
    message: str,
    category: str = "system",
    link_url: str | None = None,
) -> list[Notification]:
    """Send a notification to all active Platform Admin accounts."""
    admins = User.query.filter_by(role="admin", is_active=True).all()
    created = []
    for admin in admins:
        notif = notify_user(admin.id, title, message, category=category, link_url=link_url)
        if notif:
            created.append(notif)
    return created


def log_activity(
    action: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    details: str | None = None,
    user_id: int | None = None,
    business_id: int | None = None,
    ip_address: str | None = None,
    commit: bool = False,
) -> ActivityLog:
    """Record an auditable user or system event."""
    entry = ActivityLog(
        user_id=user_id,
        business_id=business_id,
        action=action[:160],
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry


def mark_all_notifications_read(user_id: int) -> int:
    """Mark all unread notifications for user_id as read and return updated row count."""
    updated = Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return int(updated or 0)
