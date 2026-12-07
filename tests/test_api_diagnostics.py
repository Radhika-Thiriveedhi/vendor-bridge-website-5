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
