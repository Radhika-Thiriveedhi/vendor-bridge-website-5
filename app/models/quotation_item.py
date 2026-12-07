"""Line item model for a Request for Quotation."""

from extensions import db


class QuotationItem(db.Model):
    """Represents a product and requested quantity inside an RFQ."""

    __tablename__ = "quotation_items"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("quotation_requests.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    item_name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit_of_measure = db.Column(db.String(40), nullable=False, default="pcs")
    target_unit_price = db.Column(db.Float, nullable=True)

    request = db.relationship("QuotationRequest", back_populates="items")
    product = db.relationship("Product")

    def __repr__(self) -> str:
        return f"<QuotationItem {self.item_name} x {self.quantity}>"
