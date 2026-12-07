"""Vendor management, contacts, products, and multi-business supply tests."""

from app.models import Vendor
from tests.conftest import login_as


def test_add_vendor_contacts_and_toggle_status(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    resp = client.post(
        "/vendors/add",
        data={
            "business_name": "Apex Hydraulics",
            "email": "sales@apexhydraulics.example.com",
            "phone": "+91 98111 22334",
            "city": "Pune",
            "country": "India",
            "category_focus": "Hydraulics",
            "payment_terms": "Net 45",
            "lead_time_days": 9,
            "status": "active",
            "is_preferred": "y",
            "contact_name": "Deepak Kulkarni",
            "contact_designation": "Sales Head",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Apex Hydraulics" in resp.data
    assert b"Deepak Kulkarni" in resp.data

    with app.app_context():
        vendor = Vendor.query.filter_by(email="sales@apexhydraulics.example.com").first()
        assert vendor is not None

    toggle_resp = client.post(f"/vendors/{vendor.id}/toggle-status", follow_redirects=True)
    assert toggle_resp.status_code == 200
    with app.app_context():
        refreshed = Vendor.query.filter_by(id=vendor.id).first()
        assert refreshed.status == "inactive"


def test_vendor_can_supply_multiple_businesses_and_associate_products(client, seeded_env):
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    v1_id = seeded_env["v1"].id
    resp = client.get(f"/vendors/{v1_id}")
    assert resp.status_code == 200
    assert b"Supplier One" in resp.data

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    prod_resp = client.post(
        f"/vendors/{v1_id}/products",
        data={"product_id": seeded_env["prod_a1"].id, "vendor_sku": "SUP1-BOLT", "unit_price": "22.50", "lead_time_days": "4"},
        follow_redirects=True,
    )
    assert prod_resp.status_code == 200
    assert b"SUP1-BOLT" in prod_resp.data
