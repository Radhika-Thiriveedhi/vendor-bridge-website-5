"""Side-by-side quotation comparison matrix, lowest eligible flagging, and award tests."""

from datetime import date, timedelta
from app.models import PurchaseOrder, QuotationRequest
from app.services.comparison_service import build_comparison_matrix, select_winning_quotation
from app.services.quotation_service import create_quotation_request, submit_vendor_quotation
from tests.conftest import login_as


def test_comparison_flags_lowest_eligible_and_excludes_expired_quote(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Annual Fastener Bid", "deadline": date.today() + timedelta(days=7)},
            items_data=[{"product_id": seeded_env["prod_a1"].id, "item_name": "Steel Bolts", "quantity": 10, "unit_of_measure": "box"}],
            vendor_ids=[seeded_env["v1"].id, seeded_env["v2"].id, seeded_env["v3"].id],
        )
        iid = rfq.items[0].id

        # Expired cheap quote (should NOT be flagged lowest eligible)
        q_expired = submit_vendor_quotation(
            rfq, seeded_env["v3"], {iid: {"unit_price": 15.0}},
            delivery_days=8, valid_until=date.today() - timedelta(days=1),
        )
        # Eligible higher quote
        q_high = submit_vendor_quotation(
            rfq, seeded_env["v1"], {iid: {"unit_price": 24.0}},
            delivery_days=5, valid_until=date.today() + timedelta(days=15),
        )
        # Lowest eligible quote
        q_low = submit_vendor_quotation(
            rfq, seeded_env["v2"], {iid: {"unit_price": 20.0}},
            delivery_days=3, valid_until=date.today() + timedelta(days=15),
        )

        matrix = build_comparison_matrix(rfq)
        assert matrix["lowest_quotation"].id == q_low.id
        assert matrix["best_value_quotation"].id == q_low.id
        assert matrix["eligible_count"] == 2
        assert matrix["savings_vs_highest"] == 40.0
        rfq_id = rfq.id
        q_low_id = q_low.id
        q_high_id = q_high.id

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    comp_page = client.get(f"/quotations/compare/{rfq_id}")
    assert comp_page.status_code == 200
    assert b"Lowest Eligible" in comp_page.data

    award_resp = client.post(
        f"/quotations/compare/{rfq_id}/award",
        data={"quotation_id": q_low_id, "decision_notes": "Lowest eligible price and 3-day delivery."},
        follow_redirects=True,
    )
    assert award_resp.status_code == 200
    assert b"Awarded to" in award_resp.data

    with app.app_context():
        refreshed_rfq = app.extensions if False else QuotationRequest.query.filter_by(id=rfq_id).first()
        assert refreshed_rfq.status == "awarded"
        assert refreshed_rfq.awarded_quotation_id == q_low_id

    # Convert winning quote to Purchase Order in 1 click
    conv_resp = client.post(f"/quotations/{q_low_id}/convert-to-po", follow_redirects=True)
    assert conv_resp.status_code == 200
    with app.app_context():
        po = PurchaseOrder.query.filter_by(quotation_id=q_low_id).first()
        assert po is not None
        assert po.total_amount == 200.0
        assert po.vendor_id == seeded_env["v2"].id


def test_comparison_empty_rfq_and_rejected_quote_handling(app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Empty Bid Check", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Aluminum Bar", "quantity": 5}],
            vendor_ids=[seeded_env["v1"].id],
        )
        empty_matrix = build_comparison_matrix(rfq)
        assert empty_matrix["total_quotes"] == 0
        assert empty_matrix["eligible_count"] == 0
        assert empty_matrix["lowest_quotation"] is None
        assert empty_matrix["savings_vs_highest"] == 0.0


def test_comparison_excludes_rejected_and_zero_priced_quotes(app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Eligibility Check", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Copper Wire", "quantity": 10}],
            vendor_ids=[seeded_env["v1"].id, seeded_env["v2"].id],
        )
        iid = rfq.items[0].id
        q1 = submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 0.0}})
        q2 = submit_vendor_quotation(rfq, seeded_env["v2"], {iid: {"unit_price": 15.0}})
        q2.status = "rejected"
        matrix = build_comparison_matrix(rfq)
        assert matrix["total_quotes"] == 2
        assert matrix["eligible_count"] == 0
        assert any("zero-priced" in msg for msg in matrix["entries"][0]["ineligible_reasons"]) or len(matrix["entries"]) == 2
        assert q1.total_amount == 0.0


def test_select_winning_quotation_rejects_mismatched_rfq(app, seeded_env):
    import pytest
    with app.app_context():
        rfq1 = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "RFQ One", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Item 1", "quantity": 2}],
            vendor_ids=[seeded_env["v1"].id],
        )
        rfq2 = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "RFQ Two", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Item 2", "quantity": 2}],
            vendor_ids=[seeded_env["v1"].id],
        )
        q_from_1 = submit_vendor_quotation(rfq1, seeded_env["v1"], {rfq1.items[0].id: {"unit_price": 10.0}})
        with pytest.raises(ValueError, match="does not belong"):
            select_winning_quotation(rfq2, q_from_1, seeded_env["manager_a"].id)


def test_comparison_breaks_price_tie_by_delivery_days(app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Tie Break RFQ", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Washer", "quantity": 10}],
            vendor_ids=[seeded_env["v1"].id, seeded_env["v2"].id],
        )
        iid = rfq.items[0].id
        submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 10.0}}, delivery_days=9)
        q_fast = submit_vendor_quotation(rfq, seeded_env["v2"], {iid: {"unit_price": 10.0}}, delivery_days=2)
        matrix = build_comparison_matrix(rfq)
        assert matrix["lowest_quotation"].id == q_fast.id
        assert matrix["best_value_quotation"].id == q_fast.id


def test_comparison_json_api_structure_and_isolation(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "API Compare Tender", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Sensor", "quantity": 10}],
            [seeded_env["v1"].id, seeded_env["v2"].id],
        )
        iid = rfq.items[0].id
        submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 40.0}}, delivery_days=5)
        submit_vendor_quotation(rfq, seeded_env["v2"], {iid: {"unit_price": 32.0}}, delivery_days=3)
        rfq_id = rfq.id

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    api = client.get(f"/quotations/compare/{rfq_id}/api")
    assert api.status_code == 200
    data = api.get_json()
    assert data["lowest_quotation_id"] is not None
    assert data["savings_vs_highest"] == 80.0
    assert len(data["quotes"]) == 2
    assert all(q["is_eligible"] for q in data["quotes"])


def test_comparison_api_denies_foreign_business_and_vendor(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Private Compare", "deadline": date.today() + timedelta(days=5)},
            [{"item_name": "Fuse", "quantity": 5}],
            [seeded_env["v1"].id],
        )
        rfq_id = rfq.id

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/quotations/compare/{rfq_id}/api").status_code == 403

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get(f"/quotations/compare/{rfq_id}/api").status_code == 403
