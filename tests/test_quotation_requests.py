"""Quotation Request (RFQ) creation, vendor invitation restriction, and isolation tests."""

from datetime import date, timedelta
from app.models import QuotationRequest
from tests.conftest import login_as


def test_create_rfq_and_enforce_vendor_invitation_isolation(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    resp = client.post(
        "/rfqs/create",
        data={
            "title": "Q2 Steel Bolt Replenishment",
            "deadline": (date.today() + timedelta(days=7)).isoformat(),
            "required_by_date": (date.today() + timedelta(days=20)).isoformat(),
            "payment_terms": "Net 30",
            "delivery_address": "Plant Gate 1",
            "description": "Urgent batch",
            "item_product_id[]": [str(seeded_env["prod_a1"].id)],
            "item_name[]": ["Steel Bolts"],
            "item_quantity[]": ["20"],
            "item_uom[]": ["box"],
            "item_target_price[]": ["25.00"],
            "vendor_ids": [str(seeded_env["v1"].id), str(seeded_env["v2"].id)],
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Q2 Steel Bolt Replenishment" in resp.data

    with app.app_context():
        rfq = QuotationRequest.query.filter_by(title="Q2 Steel Bolt Replenishment").first()
        assert rfq is not None
        assert rfq.business_id == seeded_env["biz_a"].id
        assert rfq.invited_vendors.count() == 2

    # Uninvited Vendor 3 MUST be denied access (403)
    login_as(client, seeded_env["v3_user"].email, seeded_env["password"])
    assert client.get(f"/rfqs/{rfq.id}").status_code == 403
    assert client.get(f"/quotations/submit/{rfq.id}").status_code == 403

    # Business B MUST NOT view Business A's private RFQ (403)
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/rfqs/{rfq.id}").status_code == 403
    assert client.get(f"/quotations/compare/{rfq.id}").status_code == 403

    # Invited Vendor 1 CAN access the RFQ
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get(f"/rfqs/{rfq.id}").status_code == 200


def test_create_rfq_deduplicates_vendors_and_generates_code(app, seeded_env):
    from app.services.quotation_service import create_quotation_request

    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Dedup RFQ", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Bearing", "quantity": 10}],
            vendor_ids=[seeded_env["v1"].id, seeded_env["v1"].id, seeded_env["v2"].id],
        )
        assert rfq.request_number.startswith("RFQ-")
        assert rfq.invited_vendors.count() == 2


def test_rfq_requires_valid_items_and_vendors(app, seeded_env):
    import pytest
    from app.services.quotation_service import create_quotation_request

    with app.app_context():
        with pytest.raises(ValueError, match="requested product or item"):
            create_quotation_request(
                seeded_env["biz_a"].id, seeded_env["manager_a"].id,
                {"title": "Bad"}, [], [seeded_env["v1"].id],
            )
        with pytest.raises(ValueError, match="at least one vendor"):
            create_quotation_request(
                seeded_env["biz_a"].id, seeded_env["manager_a"].id,
                {"title": "Bad"}, [{"item_name": "Gear", "quantity": 1}], [],
            )


def test_rfq_list_views_respect_business_isolation(client, app, seeded_env):
    from app.services.quotation_service import create_quotation_request

    with app.app_context():
        create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Alpha Only RFQ", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Bearing", "quantity": 5}],
            [seeded_env["v1"].id],
        )

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert b"Alpha Only RFQ" in client.get("/rfqs/").data

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert b"Alpha Only RFQ" not in client.get("/rfqs/").data


def test_vendor_cannot_create_or_close_buyer_rfq(client, app, seeded_env):
    from app.services.quotation_service import create_quotation_request

    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Protected Close RFQ", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Bolt", "quantity": 5}],
            [seeded_env["v1"].id],
        )
        rfq_id = rfq.id

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/rfqs/create").status_code == 403
    assert client.post(f"/rfqs/{rfq_id}/close").status_code == 403


def test_rfq_is_vendor_invited_and_status_helpers(app, seeded_env):
    from app.services.quotation_service import close_quotation_request, create_quotation_request

    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Invite Check RFQ", "deadline": date.today() + timedelta(days=4)},
            [{"item_name": "Bearing", "quantity": 4}],
            [seeded_env["v1"].id],
        )
        assert rfq.is_vendor_invited(seeded_env["v1"].id) is True
        assert rfq.is_vendor_invited(seeded_env["v3"].id) is False
        close_quotation_request(rfq, seeded_env["manager_a"].id)
        assert rfq.status == "closed"


def test_rfq_route_404_on_missing_id(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/rfqs/999999").status_code == 404
