"""Integration tests for VendorBridge public diagnostics and domain JSON APIs."""

from datetime import date, timedelta
from app.services.delivery_service import create_dispatch_for_order
from app.services.purchase_order_service import create_purchase_order
from app.services.quotation_service import create_quotation_request
from tests.conftest import login_as


def test_public_api_stats_diagnostics(client, seeded_env):
    res = client.get("/api/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data["active_businesses"] >= 2
    assert data["active_vendors"] >= 3
    assert "total_rfqs" in data and "total_purchase_orders" in data


def test_categories_api_list_business_scoping(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    res_a = client.get("/categories/api/list")
    assert res_a.status_code == 200
    assert any(c["slug"] == "raw-materials" for c in res_a.get_json())

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get("/categories/api/list").get_json() == []


def test_rfqs_api_list_tenant_and_vendor_scoping(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "JSON Scoped RFQ", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Pin", "quantity": 5}],
            [seeded_env["v1"].id],
        )
        req_num = rfq.request_number

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert any(x["request_number"] == req_num for x in client.get("/rfqs/api/list").get_json())

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert any(x["request_number"] == req_num for x in client.get("/rfqs/api/list").get_json())

    login_as(client, seeded_env["v3_user"].email, seeded_env["password"])
    assert all(x["request_number"] != req_num for x in client.get("/rfqs/api/list").get_json())

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get("/rfqs/api/list").get_json() == []


def test_purchase_orders_api_list_hides_drafts_from_vendor(client, app, seeded_env):
    with app.app_context():
        draft = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["manager_a"], seeded_env["v1"].id,
            [{"item_name": "Nut", "quantity": 10, "unit_price": 2.0}],
            {"title": "Secret API Draft", "status": "draft"},
        )
        draft_no = draft.order_number

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert any(o["order_number"] == draft_no for o in client.get("/purchase-orders/api/list").get_json())

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert all(o["order_number"] != draft_no for o in client.get("/purchase-orders/api/list").get_json())


def test_deliveries_api_list_role_scoping(client, app, seeded_env):
    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Gasket", "quantity": 5, "unit_price": 8.0}],
            {"title": "Shipment JSON PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(po, seeded_env["v1_user"], {"carrier_name": "BlueDart"})
        dlv_no = dlv.delivery_number

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert any(d["delivery_number"] == dlv_no for d in client.get("/deliveries/api/list").get_json())

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get("/deliveries/api/list").get_json() == []


def test_ratings_api_summary_for_procurement_team(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    res = client.get("/ratings/api/summary")
    assert res.status_code == 200
    assert res.get_json()["total_reviews"] == 0

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/ratings/api/summary").status_code == 403


def test_business_api_members_owner_only(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    res = client.get("/business/api/members")
    assert res.status_code == 200 and len(res.get_json()) >= 2

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/business/api/members").status_code == 403


def test_json_apis_require_authentication(client):
    protected = (
        "/categories/api/list",
        "/rfqs/api/list",
        "/purchase-orders/api/list",
        "/deliveries/api/list",
        "/ratings/api/summary",
        "/business/api/members",
        "/notifications/count",
    )
    for route in protected:
        assert client.get(route).status_code == 302


def test_health_and_stats_attach_security_headers(client):
    for endpoint in ("/health", "/api/stats"):
        res = client.get(endpoint)
        assert res.status_code == 200
        assert res.headers.get("X-Content-Type-Options") == "nosniff"
        assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
