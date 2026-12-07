"""Delivery and dispatch tracking model."""

from extensions import db
from app.models.user import utc_now


class Delivery(db.Model):
    """Represents a vendor shipment and buyer goods receipt for a Purchase Order."""

    __tablename__ = "deliveries"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False, index=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    delivery_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    dispatch_date = db.Column(db.Date, nullable=True)
    expected_delivery_date = db.Column(db.Date, nullable=True)
    delivery_date = db.Column(db.Date, nullable=True)
    carrier_name = db.Column(db.String(120), nullable=True)
    tracking_number = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="scheduled", index=True)
    dispatch_notes = db.Column(db.Text, nullable=True)
    receiving_notes = db.Column(db.Text, nullable=True)
    received_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    order = db.relationship("PurchaseOrder", back_populates="deliveries")
    business = db.relationship("Business", back_populates="deliveries")
    vendor = db.relationship("Vendor", back_populates="deliveries")
    receiver = db.relationship("User", foreign_keys=[received_by])
    items = db.relationship(
        "DeliveryItem",
        back_populates="delivery",
        cascade="all, delete-orphan",
        order_by="DeliveryItem.id",
    )

    @property
    def has_discrepancies(self) -> bool:
        """True if any delivery item recorded damaged or missing units."""
        return any((i.damaged_quantity > 0 or i.missing_quantity > 0) for i in self.items)

    @property
    def is_on_time(self) -> bool | None:
        """Evaluate whether actual receipt occurred on or before expected date."""
        if not self.delivery_date or not self.expected_delivery_date:
            return None
        return self.delivery_date <= self.expected_delivery_date

    def __repr__(self) -> str:
        return f"<Delivery {self.delivery_number} ({self.status})>"
