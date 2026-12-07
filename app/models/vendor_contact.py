"""Vendor contact person model."""

from extensions import db
from app.models.user import utc_now


class VendorContact(db.Model):
    """Stores representative contacts for a vendor organization."""

    __tablename__ = "vendor_contacts"

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    designation = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(160), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    is_primary = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    vendor = db.relationship("Vendor", back_populates="contacts")

    def __repr__(self) -> str:
        return f"<VendorContact {self.name} ({self.designation})>"
