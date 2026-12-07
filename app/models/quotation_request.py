"""Request for Quotation (RFQ) and invited vendor models."""

from extensions import db
from app.models.user import utc_now


class QuotationRequest(db.Model):
    """Represents a business's Request for Quotation sent to invited vendors."""

    __tablename__ = "quotation_requests"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    request_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    delivery_address = db.Column(db.Text, nullable=True)
    required_by_date = db.Column(db.Date, nullable=True)
    deadline = db.Column(db.Date, nullable=False)
    payment_terms = db.Column(db.String(100), nullable=True, default="Net 30")
    currency = db.Column(db.String(10), nullable=False, default="USD")
    status = db.Column(db.String(30), nullable=False, default="open", index=True)
    awarded_quotation_id = db.Column(
        db.Integer,
        db.ForeignKey("quotations.id", use_alter=True, name="fk_rfq_awarded_quotation"),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    business = db.relationship("Business", back_populates="quotation_requests")
    creator = db.relationship("User", foreign_keys=[created_by])
    items = db.relationship(
        "QuotationItem",
        back_populates="request",
        cascade="all, delete-orphan",
        order_by="QuotationItem.id",
    )
    invited_vendors = db.relationship(
        "QuotationRequestVendor",
        back_populates="request",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    quotations = db.relationship(
        "Quotation",
        back_populates="request",
        foreign_keys="Quotation.request_id",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    awarded_quotation = db.relationship(
        "Quotation",
        foreign_keys=[awarded_quotation_id],
        post_update=True,
    )

    @property
    def item_count(self) -> int:
        return len(self.items)

    def is_vendor_invited(self, vendor_id: int) -> bool:
        return self.invited_vendors.filter_by(vendor_id=vendor_id).first() is not None

    def __repr__(self) -> str:
        return f"<QuotationRequest {self.request_number} ({self.status})>"


class QuotationRequestVendor(db.Model):
    """Explicitly tracks which vendors are invited to an RFQ."""

    __tablename__ = "quotation_request_vendors"
    __table_args__ = (
        db.UniqueConstraint("request_id", "vendor_id", name="uq_rfq_vendor"),
    )

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("quotation_requests.id"), nullable=False, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    response_status = db.Column(db.String(30), nullable=False, default="invited")
    invited_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    responded_at = db.Column(db.DateTime, nullable=True)

    request = db.relationship("QuotationRequest", back_populates="invited_vendors")
    vendor = db.relationship("Vendor", back_populates="rfq_invitations")

    def __repr__(self) -> str:
        return f"<QuotationRequestVendor rfq={self.request_id} vendor={self.vendor_id}>"
