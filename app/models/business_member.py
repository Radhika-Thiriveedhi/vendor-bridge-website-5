"""Business team membership model linking owners and purchase managers."""

from extensions import db
from app.models.user import utc_now


class BusinessMember(db.Model):
    """Associates team members (owners and purchase managers) with a business."""

    __tablename__ = "business_members"
    __table_args__ = (
        db.UniqueConstraint("business_id", "user_id", name="uq_business_member_user"),
    )

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    role = db.Column(db.String(40), nullable=False, default="purchase_manager")
    department = db.Column(db.String(100), nullable=True, default="Procurement")
    status = db.Column(db.String(30), nullable=False, default="active")
    invited_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    joined_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    business = db.relationship("Business", back_populates="members")
    user = db.relationship(
        "User",
        back_populates="memberships",
        foreign_keys=[user_id],
    )
    inviter = db.relationship("User", foreign_keys=[invited_by])

    def __repr__(self) -> str:
        return f"<BusinessMember business={self.business_id} user={self.user_id} ({self.role})>"
