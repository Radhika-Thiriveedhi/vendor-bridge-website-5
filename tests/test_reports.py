"""Procurement analytics, report views, JSON summaries, and CSV/PDF export tests."""

from app.services.purchase_order_service import create_purchase_order
from tests.conftest import login_as


def test_reports_views_and_csv_pdf_exports(client, app, seeded_env):
    with app.app_context():
        create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"product_id": seeded_env["prod_a1"].id, "item_name": "Steel Bolts", "quantity": 10, "unit_price": 50.0}],
            header_data={"title": "Q1 Spend PO", "status": "approved"},
        )
        create_purchase_order(
            business_id=seeded_env["biz_b"].id,
            created_by_user=seeded_env["owner_b"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Beta Exclusive Item", "quantity": 5, "unit_price": 999.0}],
            header_data={"title": "Beta Secret PO", "status": "approved"},
        )

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    for route in ("/reports/", "/reports/spending", "/reports/vendors", "/reports/quotations", "/reports/deliveries"):
        r = client.get(route)
        assert r.status_code == 200
        assert b"Beta Secret PO" not in r.data

    summary = client.get("/reports/api/summary").get_json()
    assert summary["total_spend"] == 500.0

    for rep_type in ("spending", "vendor", "quotation", "delivery"):
        csv_resp = client.get(f"/reports/export/{rep_type}/csv")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.mimetype

        pdf_resp = client.get(f"/reports/export/{rep_type}/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.mimetype == "application/pdf"
        assert pdf_resp.data.startswith(b"%PDF")


def test_reports_empty_business_and_unsupported_export_type(client, app, seeded_env):
    from app.services.report_service import get_procurement_reports

    with app.app_context():
        empty = get_procurement_reports(seeded_env["biz_b"].id, "USD")
        assert empty["total_spend"] == 0.0
        assert empty["committed_order_count"] == 0

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get("/reports/api/summary").get_json()["total_spend"] == 0.0
    assert client.get("/reports/export/invalid_type/csv").status_code == 404
    assert client.get("/reports/export/spending/xml").status_code == 404


def test_reports_deny_vendor_and_admin_direct_tenant_views(client, seeded_env):
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/reports/").status_code == 403
    assert client.get("/reports/api/summary").status_code == 403


def test_report_csv_exports_include_expected_headers(app, seeded_env):
    from app.services.report_service import export_report_csv

    with app.app_context():
        fname, csv_body = export_report_csv("spending", seeded_env["biz_a"].id, "USD")
        assert fname.endswith(".csv")
        assert "PO #" in csv_body and "Total Amount" in csv_body
        fname_v, csv_v = export_report_csv("vendor", seeded_env["biz_a"].id, "USD")
        assert "Vendor" in csv_v and fname_v.endswith(".csv")


def test_report_pdf_exports_render_non_empty_binary(app, seeded_env):
    from app.services.report_service import export_report_pdf

    with app.app_context():
        for kind in ("quotation", "delivery"):
            fname, pdf_bytes = export_report_pdf(kind, seeded_env["biz_a"].id, "Alpha Manufacturing", "USD")
            assert fname.endswith(".pdf")
            assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 500


def test_purchase_manager_can_view_reports_and_api_summary(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/reports/").status_code == 200
    res = client.get("/reports/api/summary")
    assert res.status_code == 200
    payload = res.get_json()
    assert "on_time_deliveries" in payload and "total_rfq_savings" in payload


def test_reports_anonymous_requests_redirect_to_login(client):
    for route in ("/reports/", "/reports/spending", "/reports/api/summary"):
        assert client.get(route).status_code == 302
