"""Vendor performance rating and feedback model."""

from extensions import db
from app.models.user import utc_now


class VendorRating(db.Model):
    """Stores buyer evaluation scores for a vendor across quality, delivery, and communication."""

    __tablename__ = "vendor_ratings"

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=True, index=True)
    rated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    quality_rating = db.Column(db.Integer, nullable=False, default=5)
    delivery_rating = db.Column(db.Integer, nullable=False, default=5)
    communication_rating = db.Column(db.Integer, nullable=False, default=5)
    rating = db.Column(db.Float, nullable=False, default=5.0)
    feedback = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    vendor = db.relationship("Vendor", back_populates="ratings")
    business = db.relationship("Business", back_populates="vendor_ratings")
    order = db.relationship("PurchaseOrder")
    reviewer = db.relationship("User", foreign_keys=[rated_by])

    def __repr__(self) -> str:
        return f"<VendorRating vendor={self.vendor_id} score={self.rating}>"
