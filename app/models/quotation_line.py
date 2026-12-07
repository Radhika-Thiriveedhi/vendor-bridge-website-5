"""Vendor quotation line-item pricing model."""

from extensions import db


class QuotationLine(db.Model):
    """Stores unit price and line total for a single item in a vendor quotation."""

    __tablename__ = "quotation_lines"

    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id"), nullable=False, index=True)
    request_item_id = db.Column(db.Integer, db.ForeignKey("quotation_items.id"), nullable=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    item_name = db.Column(db.String(160), nullable=False)
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    line_total = db.Column(db.Float, nullable=False, default=0.0)
    lead_time_days = db.Column(db.Integer, nullable=True)
    remarks = db.Column(db.String(255), nullable=True)

    quotation = db.relationship("Quotation", back_populates="lines")
    request_item = db.relationship("QuotationItem")
    product = db.relationship("Product")

    def __repr__(self) -> str:
        return f"<QuotationLine {self.item_name} @ {self.unit_price}>"
