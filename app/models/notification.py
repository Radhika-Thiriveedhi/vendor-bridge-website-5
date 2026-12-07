"""In-app notification model."""

from extensions import db
from app.models.user import utc_now


class Notification(db.Model):
    """Stores user-targeted alerts for RFQs, quotes, POs, deliveries, and vendor approvals."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False, default="Procurement Update")
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, default="system")
    link_url = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification user={self.user_id} read={self.is_read}>"
