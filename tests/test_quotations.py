"""Vendor quotation submission and privacy isolation tests."""

from datetime import date, timedelta
from app.models import Quotation
from app.services.quotation_service import create_quotation_request
from tests.conftest import login_as


def test_invited_vendor_submits_quotation_with_server_totals(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Packaging Tender", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"product_id": seeded_env["prod_a2"].id, "item_name": "Export Cartons", "quantity": 100, "unit_of_measure": "pcs"}],
            vendor_ids=[seeded_env["v1"].id, seeded_env["v2"].id],
        )
        rfq_id = rfq.id
        item_id = rfq.items[0].id

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    resp = client.post(
        f"/quotations/submit/{rfq_id}",
        data={
            f"unit_price_{item_id}": "3.50",
            f"lead_time_{item_id}": "5",
            "delivery_days": "5",
            "valid_until": (date.today() + timedelta(days=15)).isoformat(),
            "tax_rate": "10",
            "discount_amount": "50",
            "shipping_cost": "25",
            "payment_terms": "Net 30",
            "notes": "Includes palletizing",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        q = Quotation.query.filter_by(request_id=rfq_id, vendor_id=seeded_env["v1"].id).first()
        assert q is not None
        # subtotal = 350; discount = 50 -> taxable 300; tax 10% = 30; shipping = 25 -> total = 355
        assert q.subtotal == 350.0
        assert q.tax_amount == 30.0
        assert q.total_amount == 355.0

    # Competing Vendor 2 MUST NOT view Vendor 1's private quotation
    login_as(client, seeded_env["v2_user"].email, seeded_env["password"])
    assert client.get(f"/quotations/{q.id}").status_code == 403

    # Business B MUST NOT view Business A's quotation
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/quotations/{q.id}").status_code == 403


def test_quotation_service_blocks_uninvited_and_closed_rfqs(app, seeded_env):
    import pytest
    from app.services.quotation_service import close_quotation_request, submit_vendor_quotation

    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Closed Guard RFQ", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Copper Gasket", "quantity": 25}],
            vendor_ids=[seeded_env["v1"].id],
        )
        iid = rfq.items[0].id
        with pytest.raises(PermissionError, match="not invited"):
            submit_vendor_quotation(rfq, seeded_env["v3"], {iid: {"unit_price": 5.0}})

        close_quotation_request(rfq, seeded_env["manager_a"].id)
        with pytest.raises(ValueError, match="no longer accepting"):
            submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 5.0}})


def test_invited_vendor_can_revise_existing_quotation(app, seeded_env):
    from app.services.quotation_service import submit_vendor_quotation

    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Revision Check", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Valve Body", "quantity": 10}],
            vendor_ids=[seeded_env["v1"].id],
        )
        iid = rfq.items[0].id
        q1 = submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 20.0}})
        q2 = submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 18.0}})
        assert q1.id == q2.id
        assert q2.total_amount == 180.0


def test_vendor_received_rfqs_only_displays_invited_requests(client, app, seeded_env):
    with app.app_context():
        create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Vendor One Exclusive Tender", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Coil", "quantity": 10}],
            [seeded_env["v1"].id],
        )

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    v1_res = client.get("/quotations/received")
    assert v1_res.status_code == 200 and b"Vendor One Exclusive Tender" in v1_res.data

    login_as(client, seeded_env["v3_user"].email, seeded_env["password"])
    v3_res = client.get("/quotations/received")
    assert v3_res.status_code == 200 and b"Vendor One Exclusive Tender" not in v3_res.data


def test_quotation_list_scoped_for_buyer_and_vendor(client, app, seeded_env):
    from app.services.quotation_service import submit_vendor_quotation

    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Visible List RFQ", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Spacer", "quantity": 4}],
            [seeded_env["v1"].id],
        )
        q = submit_vendor_quotation(rfq, seeded_env["v1"], {rfq.items[0].id: {"unit_price": 8.0}})
        q_num = q.quotation_number.encode()

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert q_num in client.get("/quotations/").data

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert q_num not in client.get("/quotations/").data
