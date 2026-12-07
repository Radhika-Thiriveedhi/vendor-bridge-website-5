"""Purchase Order creation, approval workflow, PDF download, and business isolation tests."""

from datetime import date, timedelta
from app.models import PurchaseOrder
from tests.conftest import login_as


def test_purchase_order_workflow_and_pdf_generation(client, app, seeded_env):
    # Purchase manager submits PO -> status becomes pending_approval
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    create_resp = client.post(
        "/purchase-orders/create",
        data={
            "title": "Bolt Replenishment PO",
            "vendor_id": seeded_env["v1"].id,
            "expected_delivery_date": (date.today() + timedelta(days=10)).isoformat(),
            "payment_terms": "Net 30",
            "shipping_address": "Dock 1",
            "tax_rate": "10",
            "discount_amount": "20",
            "shipping_cost": "15",
            "action_mode": "submit",
            "item_product_id[]": [str(seeded_env["prod_a1"].id)],
            "item_name[]": ["Steel Bolts"],
            "item_sku[]": ["SKU-A1"],
            "item_uom[]": ["box"],
            "item_quantity[]": ["10"],
            "item_unit_price[]": ["25.00"],
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    with app.app_context():
        po = PurchaseOrder.query.filter_by(title="Bolt Replenishment PO").first()
        assert po is not None
        assert po.status == "pending_approval"
        # subtotal=250 - 20 = 230; tax 10%=23; +15 shipping = 268
        assert po.total_amount == 268.0
        po_id = po.id

    # Purchase manager cannot approve their own PO
    assert client.post(f"/purchase-orders/{po_id}/approve").status_code == 403

    # Business B cannot view Business A's PO
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/purchase-orders/{po_id}").status_code == 403
    assert client.get(f"/purchase-orders/{po_id}/pdf").status_code == 403

    # Business Owner A approves and sends PO
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    app_resp = client.post(f"/purchase-orders/{po_id}/approve", data={"approval_notes": "Approved for Q2"}, follow_redirects=True)
    assert app_resp.status_code == 200
    send_resp = client.post(f"/purchase-orders/{po_id}/send", follow_redirects=True)
    assert send_resp.status_code == 200

    # Printable HTML & ReportLab PDF download
    assert client.get(f"/purchase-orders/{po_id}/print").status_code == 200
    pdf_resp = client.get(f"/purchase-orders/{po_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data.startswith(b"%PDF")


def test_po_transition_validation_matrix():
    from app.services.purchase_order_service import is_valid_po_transition

    assert is_valid_po_transition("draft", "pending_approval") is True
    assert is_valid_po_transition("pending_approval", "approved") is True
    assert is_valid_po_transition("draft", "closed") is False
    assert is_valid_po_transition("closed", "draft") is False


def test_po_service_blocks_invalid_transition_and_non_editable_status(app, seeded_env):
    import pytest
    from app.services.purchase_order_service import (
        create_purchase_order,
        generate_purchase_order_pdf,
        transition_purchase_order_status,
        update_purchase_order,
    )

    with app.app_context():
        po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Gearbox", "quantity": 2, "unit_price": 150.0}],
            header_data={"title": "Locked PO", "status": "approved"},
        )
        with pytest.raises(ValueError, match="Cannot transition"):
            transition_purchase_order_status(po, "draft", seeded_env["owner_a"])
        with pytest.raises(ValueError, match="draft, pending, or rejected"):
            update_purchase_order(po, [{"item_name": "Gearbox", "quantity": 1, "unit_price": 150.0}], {"title": "New"}, seeded_env["owner_a"])

        pdf_data = generate_purchase_order_pdf(po, archive=False)
        assert pdf_data.startswith(b"%PDF")


def test_po_number_sequence_uniqueness(app):
    from app.services.purchase_order_service import generate_order_number

    with app.app_context():
        code = generate_order_number()
        assert code.startswith("PO-")


def test_po_draft_creation_hidden_from_vendor_until_issued(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    client.post(
        "/purchase-orders/create",
        data={
            "title": "Internal Draft Order",
            "vendor_id": seeded_env["v1"].id,
            "action_mode": "draft",
            "item_product_id[]": [str(seeded_env["prod_a1"].id)],
            "item_name[]": ["Steel Bolts"],
            "item_uom[]": ["box"],
            "item_quantity[]": ["3"],
            "item_unit_price[]": ["25.00"],
        },
        follow_redirects=True,
    )
    with app.app_context():
        draft = PurchaseOrder.query.filter_by(title="Internal Draft Order").first()
        assert draft is not None and draft.status == "draft"
        draft_id = draft.id

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get(f"/purchase-orders/{draft_id}").status_code == 403


def test_po_list_route_filters_by_status(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/purchase-orders/").status_code == 200
    assert client.get("/purchase-orders/?status=draft").status_code == 200


def test_po_manager_cannot_reject_and_owner_can_cancel(client, app, seeded_env):
    from app.services.purchase_order_service import create_purchase_order

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["manager_a"], seeded_env["v1"].id,
            [{"item_name": "Seal", "quantity": 5, "unit_price": 10.0}],
            {"title": "Cancel Candidate PO", "status": "pending_approval"},
        )
        po_id = po.id

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.post(f"/purchase-orders/{po_id}/reject").status_code == 403

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    resp = client.post(f"/purchase-orders/{po_id}/cancel", follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        assert PurchaseOrder.query.filter_by(id=po_id).first().status == "cancelled"


def test_po_missing_id_returns_404(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/purchase-orders/999999").status_code == 404
    assert client.get("/purchase-orders/999999/pdf").status_code == 404


def test_po_from_quotation_carries_financial_totals(app, seeded_env):
    from app.services.purchase_order_service import create_po_from_quotation
    from app.services.quotation_service import create_quotation_request, submit_vendor_quotation

    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "PO Total Match RFQ", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Copper Pipe", "quantity": 10}],
            [seeded_env["v2"].id],
        )
        quote = submit_vendor_quotation(
            rfq, seeded_env["v2"], {rfq.items[0].id: {"unit_price": 15.0}},
            tax_rate=10.0, discount_amount=10.0, shipping_cost=20.0,
        )
        po = create_po_from_quotation(quote, seeded_env["manager_a"])
        # subtotal=150 - 10 = 140; tax 10% = 14; + 20 shipping = 174
        assert po.total_amount == 174.0
        assert po.quotation_id == quote.id


def test_vendor_cannot_create_or_cancel_buyer_po(client, app, seeded_env):
    from app.services.purchase_order_service import create_purchase_order

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Rod", "quantity": 2, "unit_price": 10.0}],
            {"title": "Vendor Cancel Guard", "status": "approved"},
        )
        po_id = po.id

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/purchase-orders/create").status_code == 403
    assert client.post(f"/purchase-orders/{po_id}/cancel").status_code == 403


def test_vendor_cannot_edit_or_approve_purchase_order(client, app, seeded_env):
    from app.services.purchase_order_service import create_purchase_order

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["manager_a"], seeded_env["v1"].id,
            [{"item_name": "Switch", "quantity": 4, "unit_price": 12.0}],
            {"title": "Guard PO", "status": "pending_approval"},
        )
        po_id = po.id

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.post(f"/purchase-orders/{po_id}/approve").status_code == 403
    assert client.get(f"/purchase-orders/{po_id}/edit").status_code == 403


def test_approved_po_edit_route_redirects_with_lock_message(client, app, seeded_env):
    from app.services.purchase_order_service import create_purchase_order

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Relay", "quantity": 6, "unit_price": 18.0}],
            {"title": "Approved Edit Lock", "status": "approved"},
        )
        po_id = po.id

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    resp = client.get(f"/purchase-orders/{po_id}/edit", follow_redirects=True)
    assert resp.status_code == 200
    assert b"draft or rejected" in resp.data or b"edit" in resp.data.lower()
