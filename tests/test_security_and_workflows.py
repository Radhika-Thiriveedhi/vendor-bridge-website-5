"""Additional coverage for file uploads, PO edits/rejections, delivery transit, admin toggles, and APIs."""

import io
from datetime import date, timedelta
from app.models import Delivery, PurchaseOrder, QuotationRequest, User
from app.services.purchase_order_service import create_purchase_order
from app.services.quotation_service import create_quotation_request
from app.utils.file_handler import resolve_upload_path
from tests.conftest import login_as


def test_file_upload_and_path_traversal_guard(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    resp = client.post(
        "/vendors/add",
        data={
            "business_name": "Doc Verified Vendor",
            "email": "docs@docvendor.example.com",
            "status": "active",
            "document": (io.BytesIO(b"%PDF-1.4 test compliance doc"), "compliance.pdf"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Doc Verified Vendor" in resp.data

    with app.app_context():
        assert resolve_upload_path("../../config.py") is None


def test_forgot_password_and_dashboard_chart_apis(client, app, seeded_env):
    resp = client.post(
        "/auth/forgot-password",
        data={"email": seeded_env["owner_a"].email, "new_password": "UpdatedPass#2026"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Password updated successfully" in resp.data

    login_as(client, seeded_env["owner_a"].email, "UpdatedPass#2026")
    assert client.get("/dashboard/owner").status_code == 200
    chart_json = client.get("/dashboard/api/charts").get_json()
    assert "monthly_labels" in chart_json

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/dashboard/vendor").status_code == 200
    assert client.get("/dashboard/api/charts").status_code == 200


def test_po_edit_reject_cancel_and_delivery_transit_updates(client, app, seeded_env):
    with app.app_context():
        po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["manager_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"product_id": seeded_env["prod_a1"].id, "item_name": "Steel Bolts", "quantity": 5, "unit_price": 20.0}],
            header_data={"title": "Editable PO", "status": "pending_approval"},
        )
        po_id = po.id

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.post(f"/purchase-orders/{po_id}/reject", data={"approval_notes": "Revise qty"}, follow_redirects=True).status_code == 200

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    edit_resp = client.post(
        f"/purchase-orders/{po_id}/edit",
        data={
            "title": "Revised Editable PO",
            "vendor_id": seeded_env["v1"].id,
            "payment_terms": "Net 45",
            "tax_rate": "5",
            "discount_amount": "0",
            "shipping_cost": "10",
            "action_mode": "submit",
            "item_product_id[]": [str(seeded_env["prod_a1"].id)],
            "item_name[]": ["Steel Bolts"],
            "item_sku[]": ["SKU-A1"],
            "item_uom[]": ["box"],
            "item_quantity[]": ["8"],
            "item_unit_price[]": ["20.00"],
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Revised Editable PO" in edit_resp.data

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    client.post(f"/purchase-orders/{po_id}/approve", follow_redirects=True)
    client.post(f"/purchase-orders/{po_id}/send", follow_redirects=True)

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    client.post(f"/deliveries/dispatch/{po_id}", data={"status": "dispatched", "carrier_name": "DHL"}, follow_redirects=True)
    with app.app_context():
        dlv = Delivery.query.filter_by(order_id=po_id).first()
        dlv_id = dlv.id
    assert client.post(f"/deliveries/{dlv_id}/update", data={"status": "in_transit", "tracking_number": "DHL-99"}, follow_redirects=True).status_code == 200
    assert client.get(f"/deliveries/{dlv_id}").status_code == 200


def test_rfq_close_and_admin_user_business_toggles(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Closable RFQ", "deadline": date.today() + timedelta(days=3)},
            items_data=[{"item_name": "Custom Bracket", "quantity": 5, "unit_of_measure": "pcs"}],
            vendor_ids=[seeded_env["v1"].id],
        )
        rfq_id = rfq.id

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.post(f"/rfqs/{rfq_id}/close", follow_redirects=True).status_code == 200
    with app.app_context():
        assert QuotationRequest.query.filter_by(id=rfq_id).first().status == "closed"

    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    assert client.get("/admin/api/summary").status_code == 200
    assert client.post(f"/admin/businesses/{seeded_env['biz_b'].id}/status", data={"status": "suspended"}, follow_redirects=True).status_code == 200
    assert client.post(f"/admin/users/{seeded_env['v3_user'].id}/toggle", follow_redirects=True).status_code == 200
    with app.app_context():
        u3 = User.query.filter_by(id=seeded_env["v3_user"].id).first()
        assert u3.is_active is False


def test_upload_route_rejects_anonymous_and_missing_paths(client, seeded_env):
    assert client.get("/uploads/vendor_documents/nonexistent.pdf").status_code == 302
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/uploads/vendor_documents/nonexistent.pdf").status_code == 404


def test_resolve_upload_path_rejects_empty_and_escape_attempts(app):
    with app.app_context():
        assert resolve_upload_path("") is None
        assert resolve_upload_path("../../../etc/passwd") is None
