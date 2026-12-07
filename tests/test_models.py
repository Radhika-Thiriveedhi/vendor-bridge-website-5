"""Unit tests for core SQLAlchemy model properties, hashes, and repr methods."""

from datetime import date, timedelta
from app.models import Delivery, DeliveryItem, PurchaseOrder, PurchaseOrderItem, User


def test_user_password_hashing_and_role_label(app):
    with app.app_context():
        u = User(name="Priya", email="priya@example.com", role="purchase_manager")
        u.set_password("StrongPass#2026")
        assert u.check_password("StrongPass#2026") is True
        assert u.check_password("WrongPass") is False
        assert u.role_label == "Purchase Manager"
        assert "priya@example.com" in repr(u)
