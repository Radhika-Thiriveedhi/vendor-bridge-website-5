"""Delivery item receiving and inspection line model."""

from extensions import db


class DeliveryItem(db.Model):
    """Tracks received, damaged, and missing quantities per PO line item."""

    __tablename__ = "delivery_items"

    id = db.Column(db.Integer, primary_key=True)
    delivery_id = db.Column(db.Integer, db.ForeignKey("deliveries.id"), nullable=False, index=True)
    po_item_id = db.Column(db.Integer, db.ForeignKey("purchase_order_items.id"), nullable=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    item_name = db.Column(db.String(160), nullable=False)
    ordered_quantity = db.Column(db.Float, nullable=False, default=0.0)
    dispatched_quantity = db.Column(db.Float, nullable=False, default=0.0)
    received_quantity = db.Column(db.Float, nullable=False, default=0.0)
    damaged_quantity = db.Column(db.Float, nullable=False, default=0.0)
    missing_quantity = db.Column(db.Float, nullable=False, default=0.0)
    condition_status = db.Column(db.String(30), nullable=False, default="pending")
    remarks = db.Column(db.String(255), nullable=True)

    delivery = db.relationship("Delivery", back_populates="items")
    po_item = db.relationship("PurchaseOrderItem")
    product = db.relationship("Product")

    def __repr__(self) -> str:
        return f"<DeliveryItem {self.item_name} recv={self.received_quantity}>"
