"""Vendor quotation response header model."""

from extensions import db
from app.models.mixins import FinancialAmountsMixin
from app.models.user import utc_now


class Quotation(FinancialAmountsMixin, db.Model):
    """Stores a vendor's price quotation submitted for a specific RFQ."""

    __tablename__ = "quotations"
    __table_args__ = (
        db.UniqueConstraint("request_id", "vendor_id", name="uq_quotation_rfq_vendor"),
    )

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("quotation_requests.id"), nullable=False, index=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    quotation_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    delivery_days = db.Column(db.Integer, nullable=False, default=7)
    valid_until = db.Column(db.Date, nullable=True)
    payment_terms = db.Column(db.String(100), nullable=True, default="Net 30")
    notes = db.Column(db.Text, nullable=True)
    attachment_path = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="submitted", index=True)
    decision_notes = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    request = db.relationship(
        "QuotationRequest",
        back_populates="quotations",
        foreign_keys=[request_id],
    )
    business = db.relationship("Business", back_populates="quotations")
    vendor = db.relationship("Vendor", back_populates="quotations")
    lines = db.relationship(
        "QuotationLine",
        back_populates="quotation",
        cascade="all, delete-orphan",
        order_by="QuotationLine.id",
    )

    def __repr__(self) -> str:
        return f"<Quotation {self.quotation_number} (${self.total_amount:.2f})>"
