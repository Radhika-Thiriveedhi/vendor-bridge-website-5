"""Purchase Order line-item model."""

from extensions import db


class PurchaseOrderItem(db.Model):
    """Ordered product line item with cumulative receiving tracking."""

    __tablename__ = "purchase_order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    item_name = db.Column(db.String(160), nullable=False)
    sku = db.Column(db.String(60), nullable=True)
    unit_of_measure = db.Column(db.String(40), nullable=False, default="pcs")
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    tax_percent = db.Column(db.Float, nullable=False, default=0.0)
    line_total = db.Column(db.Float, nullable=False, default=0.0)
    received_quantity = db.Column(db.Float, nullable=False, default=0.0)

    order = db.relationship("PurchaseOrder", back_populates="items")
    product = db.relationship("Product")

    @property
    def remaining_quantity(self) -> float:
        """Quantity still pending receipt."""
        return max(0.0, round(self.quantity - self.received_quantity, 2))

    def __repr__(self) -> str:
        return f"<PurchaseOrderItem {self.item_name} ({self.received_quantity}/{self.quantity})>"
