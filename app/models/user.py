"""User account model and Flask-Login integration."""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager


def utc_now() -> datetime:
    """Return a naive UTC timestamp without invoking deprecated datetime.utcnow."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Represents a platform user across all four VendorBridge roles."""

    __tablename__ = "users"

    VALID_ROLES = ("business_owner", "purchase_manager", "vendor", "admin")

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(40), nullable=False, default="business_owner", index=True)
    phone = db.Column(db.String(40), nullable=True)
    job_title = db.Column(db.String(100), nullable=True)
    avatar_path = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    reset_token = db.Column(db.String(128), nullable=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    owned_businesses = db.relationship(
        "Business",
        back_populates="owner",
        foreign_keys="Business.owner_id",
        lazy="dynamic",
    )
    memberships = db.relationship(
        "BusinessMember",
        back_populates="user",
        foreign_keys="BusinessMember.user_id",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    vendor_profile = db.relationship(
        "Vendor",
        back_populates="user",
        uselist=False,
        foreign_keys="Vendor.user_id",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    activity_logs = db.relationship(
        "ActivityLog",
        back_populates="user",
        lazy="dynamic",
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store a user password securely."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    @property
    def role_label(self) -> str:
        """Return a human-readable display name for the user's role."""
        labels = {
            "business_owner": "Business Owner",
            "purchase_manager": "Purchase Manager",
            "vendor": "Vendor / Supplier",
            "admin": "Platform Admin",
        }
        return labels.get(self.role, self.role.replace("_", " ").title())

    @property
    def unread_notification_count(self) -> int:
        """Count unread notifications for the authenticated user."""
        return self.notifications.filter_by(is_read=False).count()

    def get_active_business(self):
        """Return the primary active Business associated with this owner or manager."""
        if self.role == "business_owner":
            owned = self.owned_businesses.filter_by(status="active").first() or self.owned_businesses.first()
            if owned:
                return owned
        membership = self.memberships.filter_by(status="active").first()
        if membership:
            return membership.business
        return None

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    """Load user for Flask-Login session tracking."""
    if not user_id:
        return None
    try:
        user = db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
    if user and not user.is_active:
        return None
    return user
