"""Delivery dispatch, partial goods receiving, damaged/missing tracking, and PO closure tests."""

from datetime import date, timedelta
from app.models import Delivery, PurchaseOrder
from app.services.purchase_order_service import create_purchase_order
from tests.conftest import login_as


def test_partial_deliveries_and_discrepancy_tracking(client, app, seeded_env):
    with app.app_context():
        po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"product_id": seeded_env["prod_a1"].id, "item_name": "Steel Bolts", "quantity": 100, "unit_price": 20.0}],
            header_data={"title": "Partial Delivery Test PO", "status": "approved", "expected_delivery_date": date.today() + timedelta(days=7)},
        )
        po_id = po.id
        po_item_id = po.items[0].id

    # Vendor 1 dispatches first 60 units
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    disp1 = client.post(
        f"/deliveries/dispatch/{po_id}",
        data={
            "dispatch_date": date.today().isoformat(),
            "expected_delivery_date": (date.today() + timedelta(days=3)).isoformat(),
            "carrier_name": "BlueDart",
            "tracking_number": "TRK-001",
            "status": "dispatched",
            f"dispatch_qty_{po_item_id}": "60",
        },
        follow_redirects=True,
    )
    assert disp1.status_code == 200
    with app.app_context():
        dlv1 = Delivery.query.filter_by(order_id=po_id).first()
        assert dlv1 is not None
        dlv1_id = dlv1.id
        d1_item_id = dlv1.items[0].id

    # Buyer receives 58 good + 2 damaged -> PO status becomes partially_received
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    rec1 = client.post(
        f"/deliveries/{dlv1_id}/receive",
        data={
            "delivery_date": date.today().isoformat(),
            "receiving_notes": "2 boxes crushed in transit",
            f"received_{d1_item_id}": "58",
            f"damaged_{d1_item_id}": "2",
            f"missing_{d1_item_id}": "0",
            f"remarks_{d1_item_id}": "2 dented boxes",
        },
        follow_redirects=True,
    )
    assert rec1.status_code == 200
    with app.app_context():
        po_ref = PurchaseOrder.query.filter_by(id=po_id).first()
        assert po_ref.status == "partially_received"
        assert po_ref.items[0].received_quantity == 58.0
        dlv1_ref = Delivery.query.filter_by(id=dlv1_id).first()
        assert dlv1_ref.status == "issue_reported"
        assert dlv1_ref.has_discrepancies is True

    # Vendor 1 dispatches remaining 42 units
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    disp2 = client.post(
        f"/deliveries/dispatch/{po_id}",
        data={
            "dispatch_date": date.today().isoformat(),
            "expected_delivery_date": (date.today() + timedelta(days=2)).isoformat(),
            "carrier_name": "BlueDart",
            "tracking_number": "TRK-002",
            "status": "delivered",
            f"dispatch_qty_{po_item_id}": "42",
        },
        follow_redirects=True,
    )
    assert disp2.status_code == 200
    with app.app_context():
        dlv2 = Delivery.query.filter_by(tracking_number="TRK-002").first()
        dlv2_id = dlv2.id
        d2_item_id = dlv2.items[0].id

    # Buyer receives remaining 42 and closes PO
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    rec2 = client.post(
        f"/deliveries/{dlv2_id}/receive",
        data={
            "delivery_date": date.today().isoformat(),
            "receiving_notes": "Replacement complete",
            "close_order": "y",
            f"received_{d2_item_id}": "42",
            f"damaged_{d2_item_id}": "0",
            f"missing_{d2_item_id}": "0",
        },
        follow_redirects=True,
    )
    assert rec2.status_code == 200
    with app.app_context():
        po_final = PurchaseOrder.query.filter_by(id=po_id).first()
        assert po_final.status == "closed"
        assert po_final.items[0].received_quantity == 100.0


def test_dispatch_rejects_unapproved_or_cancelled_orders(app, seeded_env):
    import pytest
    from app.services.delivery_service import create_dispatch_for_order

    with app.app_context():
        for bad_status in ("draft", "pending_approval", "rejected", "cancelled"):
            po = create_purchase_order(
                business_id=seeded_env["biz_a"].id,
                created_by_user=seeded_env["manager_a"],
                vendor_id=seeded_env["v1"].id,
                items_data=[{"item_name": "Valve", "quantity": 4, "unit_price": 30.0}],
                header_data={"title": f"Order {bad_status}", "status": bad_status},
            )
            with pytest.raises(ValueError, match="approved or issued"):
                create_dispatch_for_order(po, seeded_env["v1_user"], {})


def test_generate_delivery_number_format(app):
    from app.services.delivery_service import generate_delivery_number

    with app.app_context():
        num = generate_delivery_number()
        assert num.startswith("DLV-")


def test_delivery_transit_status_sequence_and_invalid_fallback(app, seeded_env):
    from app.services.delivery_service import create_dispatch_for_order, update_delivery_transit_status

    with app.app_context():
        po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Motor", "quantity": 2, "unit_price": 500.0}],
            header_data={"title": "Transit PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(po, seeded_env["v1_user"], {"status": "scheduled"})
        assert po.status == "sent"

        update_delivery_transit_status(dlv, seeded_env["v1_user"], {"status": "in_transit", "carrier_name": "Delhivery"})
        assert dlv.status == "in_transit"
        assert dlv.carrier_name == "Delhivery"

        # Invalid status keeps current status safely
        update_delivery_transit_status(dlv, seeded_env["v1_user"], {"status": "bogus_status"})
        assert dlv.status == "in_transit"


def test_delivery_routes_enforce_tenant_and_vendor_isolation(client, app, seeded_env):
    from app.services.delivery_service import create_dispatch_for_order

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Spacer", "quantity": 5, "unit_price": 12.0}],
            {"title": "Isolated Shipment PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(po, seeded_env["v1_user"], {"carrier_name": "DTDC"})
        dlv_id = dlv.id

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/deliveries/{dlv_id}").status_code == 403
    assert client.get(f"/deliveries/{dlv_id}/receive").status_code == 403

    login_as(client, seeded_env["v2_user"].email, seeded_env["password"])
    assert client.get(f"/deliveries/{dlv_id}").status_code == 403


def test_delivery_list_and_missing_id_404(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/deliveries/").status_code == 200
    assert client.get("/deliveries/999999").status_code == 404


def test_delivery_partial_receipt_updates_condition_and_po_status(app, seeded_env):
    from app.services.delivery_service import create_dispatch_for_order, record_goods_receipt

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Filter", "quantity": 50, "unit_price": 10.0}],
            {"title": "Partial Check PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(po, seeded_env["v1_user"], {"carrier_name": "UPS"})
        record_goods_receipt(dlv, seeded_env["manager_a"], {dlv.items[0].id: {"received_quantity": 25.0}})
        assert dlv.items[0].condition_status == "partial"
        assert po.status == "partially_received"


def test_delivery_missing_quantity_triggers_issue_reported_flag(app, seeded_env):
    from app.services.delivery_service import create_dispatch_for_order, record_goods_receipt

    with app.app_context():
        po = create_purchase_order(
            seeded_env["biz_a"].id, seeded_env["owner_a"], seeded_env["v1"].id,
            [{"item_name": "Valve", "quantity": 10, "unit_price": 15.0}],
            {"title": "Shortage Flag PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(po, seeded_env["v1_user"], {"carrier_name": "DHL"})
        record_goods_receipt(
            dlv, seeded_env["manager_a"],
            {dlv.items[0].id: {"received_quantity": 8.0, "damaged_quantity": 0.0, "missing_quantity": 2.0}},
        )
        assert dlv.status == "issue_reported"
        assert dlv.items[0].condition_status == "missing"
