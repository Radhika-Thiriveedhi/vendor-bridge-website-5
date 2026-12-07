"""Business entity model for tenant-isolated procurement workspaces."""

from extensions import db
from app.models.user import utc_now


class Business(db.Model):
    """Represents a registered buyer organization using VendorBridge."""

    __tablename__ = "businesses"

    id = db.Column(db.Integer, primary_key=True)
    business_name = db.Column(db.String(160), nullable=False, index=True)
    legal_name = db.Column(db.String(180), nullable=True)
    registration_number = db.Column(db.String(80), nullable=True)
    tax_id = db.Column(db.String(80), nullable=True)
    industry = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    website = db.Column(db.String(200), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    country = db.Column(db.String(100), nullable=True, default="India")
    currency = db.Column(db.String(10), nullable=False, default="USD")
    logo_path = db.Column(db.String(255), nullable=True)
    document_path = db.Column(db.String(255), nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="active")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    owner = db.relationship(
        "User",
        back_populates="owned_businesses",
        foreign_keys=[owner_id],
    )
    members = db.relationship(
        "BusinessMember",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    vendor_links = db.relationship(
        "BusinessVendor",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    categories = db.relationship(
        "Category",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    products = db.relationship(
        "Product",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    quotation_requests = db.relationship(
        "QuotationRequest",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    quotations = db.relationship(
        "Quotation",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    purchase_orders = db.relationship(
        "PurchaseOrder",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    deliveries = db.relationship(
        "Delivery",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    vendor_ratings = db.relationship(
        "VendorRating",
        back_populates="business",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Business {self.business_name}>"
