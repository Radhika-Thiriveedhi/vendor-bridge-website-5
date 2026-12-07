"""Platform audit and activity history model."""

from extensions import db
from app.models.user import utc_now


class ActivityLog(db.Model):
    """Records auditable procurement and administrative actions across VendorBridge."""

    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True, index=True)
    action = db.Column(db.String(160), nullable=False, index=True)
    entity_type = db.Column(db.String(60), nullable=True)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)

    user = db.relationship("User", back_populates="activity_logs")
    business = db.relationship("Business")

    def __repr__(self) -> str:
        return f"<ActivityLog {self.action} ({self.entity_type}:{self.entity_id})>"
