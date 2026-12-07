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


def test_vendor_service_search_status_and_preferred_filter(app, seeded_env):
    from app.services.vendor_service import ensure_business_vendor_link, get_vendors_for_business

    with app.app_context():
        pref = get_vendors_for_business(seeded_env["biz_a"].id, status="preferred")
        assert len(pref) == 1 and pref[0]["vendor"].id == seeded_env["v1"].id

        search = get_vendors_for_business(seeded_env["biz_a"].id, search="Supplier Two")
        assert len(search) == 1 and search[0]["vendor"].id == seeded_env["v2"].id

        link1 = ensure_business_vendor_link(seeded_env["biz_a"].id, seeded_env["v3"].id)
        link2 = ensure_business_vendor_link(seeded_env["biz_a"].id, seeded_env["v3"].id)
        assert link1.id == link2.id


def test_vendor_business_history_isolation(app, seeded_env):
    from app.services.purchase_order_service import create_purchase_order
    from app.services.vendor_service import get_vendor_business_history

    with app.app_context():
        create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Alpha Part", "quantity": 1, "unit_price": 40.0}],
            {"title": "Alpha Secret Order", "status": "approved"},
        )
        hist_b = get_vendor_business_history(seeded_env["biz_b"].id, seeded_env["v1"].id)
        assert len(hist_b["orders"]) == 0


def test_vendor_edit_and_directory_search_api(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    v1_id = seeded_env["v1"].id
    # Buyer cannot edit marketplace vendor profile not created by their business
    assert client.post(f"/vendors/{v1_id}/edit", data={"business_name": "X", "email": "vendor1@example.com"}).status_code == 403

    api_res = client.get("/vendors/api/list")
    assert api_res.status_code == 200 and len(api_res.get_json()) >= 2

    # Owning vendor user can edit their own profile
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    edit_resp = client.post(
        f"/vendors/{v1_id}/edit",
        data={
            "business_name": "Supplier One Industrial",
            "email": "vendor1@example.com",
            "city": "Bengaluru",
            "country": "India",
            "payment_terms": "Net 45",
            "lead_time_days": 4,
            "status": "active",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Supplier One Industrial" in edit_resp.data


def test_vendor_directory_search_filter_render(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    page = client.get("/vendors/?q=Supplier+Two")
    assert page.status_code == 200
    assert b"Supplier Two" in page.data


def test_vendor_performance_page_and_business_linking(client, seeded_env):
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    v2_id = seeded_env["v2"].id
    assert client.get(f"/vendors/{v2_id}/performance").status_code == 200
    link_resp = client.post(f"/vendors/{v2_id}/link", follow_redirects=True)
    assert link_resp.status_code == 200


def test_vendor_add_contact_route(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    resp = client.post(
        f"/vendors/{seeded_env['v1'].id}/contacts/add",
        data={"name": "Meera Nair", "designation": "Account Lead", "email": "meera@example.com"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Meera Nair" in resp.data


def test_vendor_missing_id_returns_404(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/vendors/999999").status_code == 404
    assert client.get("/vendors/999999/performance").status_code == 404


def test_vendor_cannot_link_or_toggle_other_vendor(client, seeded_env):
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.post(f"/vendors/{seeded_env['v2'].id}/toggle-status").status_code == 403
    assert client.post(f"/vendors/{seeded_env['v2'].id}/link").status_code == 403
