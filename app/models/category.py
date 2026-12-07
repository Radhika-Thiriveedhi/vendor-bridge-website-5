"""Product category model."""

from extensions import db
from app.models.user import utc_now


class Category(db.Model):
    """Product and service classification category."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    slug = db.Column(db.String(120), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    business = db.relationship("Business", back_populates="categories")
    products = db.relationship("Product", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Category {self.name}>"
