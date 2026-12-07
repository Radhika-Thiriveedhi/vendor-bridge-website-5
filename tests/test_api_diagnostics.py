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
