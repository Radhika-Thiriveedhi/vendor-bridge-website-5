"""Vendor profile and business-to-vendor relationship models."""

from extensions import db
from app.models.user import utc_now


class Vendor(db.Model):
    """Represents a supplier/vendor that can serve multiple businesses."""

    __tablename__ = "vendors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, unique=True, index=True)
    created_by_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True, index=True)
    business_name = db.Column(db.String(160), nullable=False, index=True)
    registration_number = db.Column(db.String(80), nullable=True)
    tax_id = db.Column(db.String(80), nullable=True)
    email = db.Column(db.String(160), nullable=False, index=True)
    phone = db.Column(db.String(40), nullable=True)
    website = db.Column(db.String(200), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    country = db.Column(db.String(100), nullable=True, default="India")
    category_focus = db.Column(db.String(140), nullable=True)
    payment_terms = db.Column(db.String(80), nullable=True, default="Net 30")
    lead_time_days = db.Column(db.Integer, nullable=False, default=7)
    description = db.Column(db.Text, nullable=True)
    document_path = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="vendor_profile", foreign_keys=[user_id])
    contacts = db.relationship(
        "VendorContact",
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    business_links = db.relationship(
        "BusinessVendor",
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    products = db.relationship(
        "Product",
        back_populates="vendor",
        lazy="dynamic",
    )
    vendor_products = db.relationship(
        "VendorProduct",
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    rfq_invitations = db.relationship(
        "QuotationRequestVendor",
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    quotations = db.relationship(
        "Quotation",
        back_populates="vendor",
        lazy="dynamic",
    )
    purchase_orders = db.relationship(
        "PurchaseOrder",
        back_populates="vendor",
        lazy="dynamic",
    )
    deliveries = db.relationship(
        "Delivery",
        back_populates="vendor",
        lazy="dynamic",
    )
    ratings = db.relationship(
        "VendorRating",
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @property
    def average_rating(self) -> float:
        """Compute average overall rating across all submitted reviews."""
        rows = self.ratings.all()
        if not rows:
            return 0.0
        return round(sum(r.rating for r in rows) / len(rows), 2)

    @property
    def rating_count(self) -> int:
        """Return total number of evaluations received."""
        return self.ratings.count()

    def __repr__(self) -> str:
        return f"<Vendor {self.business_name} ({self.status})>"


class BusinessVendor(db.Model):
    """Links a vendor to a specific buyer business roster with private status/notes."""

    __tablename__ = "business_vendors"
    __table_args__ = (
        db.UniqueConstraint("business_id", "vendor_id", name="uq_business_vendor"),
    )

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    relationship_status = db.Column(db.String(30), nullable=False, default="active")
    is_preferred = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text, nullable=True)
    added_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    business = db.relationship("Business", back_populates="vendor_links")
    vendor = db.relationship("Vendor", back_populates="business_links")

    def __repr__(self) -> str:
        return f"<BusinessVendor business={self.business_id} vendor={self.vendor_id}>"
