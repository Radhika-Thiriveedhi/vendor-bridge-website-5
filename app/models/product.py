"""Product and vendor-product association models."""

from extensions import db
from app.models.user import utc_now


class Product(db.Model):
    """Represents a procureable good or service in the catalog."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=True, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True, index=True)
    sku = db.Column(db.String(60), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    unit_of_measure = db.Column(db.String(40), nullable=False, default="pcs")
    reference_price = db.Column(db.Float, nullable=False, default=0.0)
    min_order_qty = db.Column(db.Integer, nullable=False, default=1)
    image_path = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    business = db.relationship("Business", back_populates="products")
    vendor = db.relationship("Vendor", back_populates="products")
    category = db.relationship("Category", back_populates="products")
    vendor_links = db.relationship(
        "VendorProduct",
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Product {self.sku} - {self.name}>"


class VendorProduct(db.Model):
    """Links vendors to catalog products with vendor-specific SKU and pricing."""

    __tablename__ = "vendor_products"
    __table_args__ = (
        db.UniqueConstraint("vendor_id", "product_id", name="uq_vendor_product"),
    )

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    vendor_sku = db.Column(db.String(60), nullable=True)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    lead_time_days = db.Column(db.Integer, nullable=False, default=5)
    is_available = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    vendor = db.relationship("Vendor", back_populates="vendor_products")
    product = db.relationship("Product", back_populates="vendor_links")

    def __repr__(self) -> str:
        return f"<VendorProduct vendor={self.vendor_id} product={self.product_id}>"
