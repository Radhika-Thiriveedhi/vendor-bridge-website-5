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


def test_po_fulfillment_and_delivery_properties():
    po = PurchaseOrder(order_number="PO-2026-0999", title="Test PO")
    po.items = [
        PurchaseOrderItem(item_name="A", quantity=10.0, unit_price=5.0, line_total=50.0, received_quantity=5.0),
        PurchaseOrderItem(item_name="B", quantity=10.0, unit_price=5.0, line_total=50.0, received_quantity=10.0),
    ]
    assert po.fulfillment_percentage == 75.0

    dlv = Delivery(
        delivery_number="DLV-2026-0999",
        expected_delivery_date=date.today(),
        delivery_date=date.today() - timedelta(days=1),
    )
    dlv.items = [DeliveryItem(item_name="A", ordered_quantity=10, dispatched_quantity=10, damaged_quantity=1)]
    assert dlv.has_discrepancies is True
    assert dlv.is_on_time is True
