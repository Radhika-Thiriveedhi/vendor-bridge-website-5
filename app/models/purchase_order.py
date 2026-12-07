"""Purchase Order header model."""

from datetime import date
from extensions import db
from app.models.user import utc_now


class PurchaseOrder(db.Model):
    """Represents a formal business purchase order issued to a vendor."""

    __tablename__ = "purchase_orders"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id"), nullable=True, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    order_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    order_date = db.Column(db.Date, nullable=False, default=date.today)
    expected_delivery_date = db.Column(db.Date, nullable=True)
    shipping_address = db.Column(db.Text, nullable=True)
    payment_terms = db.Column(db.String(100), nullable=True, default="Net 30")
    currency = db.Column(db.String(10), nullable=False, default="USD")
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    tax_rate = db.Column(db.Float, nullable=False, default=0.0)
    tax_amount = db.Column(db.Float, nullable=False, default=0.0)
    discount_amount = db.Column(db.Float, nullable=False, default=0.0)
    shipping_cost = db.Column(db.Float, nullable=False, default=0.0)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(30), nullable=False, default="draft", index=True)
    notes = db.Column(db.Text, nullable=True)
    approval_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    business = db.relationship("Business", back_populates="purchase_orders")
    vendor = db.relationship("Vendor", back_populates="purchase_orders")
    quotation = db.relationship("Quotation", foreign_keys=[quotation_id])
    creator = db.relationship("User", foreign_keys=[created_by])
    approver = db.relationship("User", foreign_keys=[approved_by])
    items = db.relationship(
        "PurchaseOrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="PurchaseOrderItem.id",
    )
    deliveries = db.relationship(
        "Delivery",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @property
    def fulfillment_percentage(self) -> float:
        """Return overall received percentage across ordered item quantities."""
        ordered = sum(item.quantity for item in self.items)
        if ordered <= 0:
            return 0.0
        received = sum(min(item.received_quantity, item.quantity) for item in self.items)
        return round((received / ordered) * 100.0, 1)

    def __repr__(self) -> str:
        return f"<PurchaseOrder {self.order_number} ({self.status})>"
