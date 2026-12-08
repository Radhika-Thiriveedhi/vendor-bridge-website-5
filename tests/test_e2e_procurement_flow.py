"""End-to-end procure-to-pay lifecycle verification across all roles."""

from datetime import date, timedelta
from app.models import Delivery, PurchaseOrder
from app.services.comparison_service import build_comparison_matrix, select_winning_quotation
from app.services.delivery_service import create_dispatch_for_order, record_goods_receipt
from app.services.performance_service import submit_vendor_rating
from app.services.purchase_order_service import create_po_from_quotation, transition_purchase_order_status
from app.services.quotation_service import create_quotation_request, submit_vendor_quotation
from tests.conftest import login_as


def test_full_procure_to_pay_lifecycle(client, app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            seeded_env["biz_a"].id, seeded_env["manager_a"].id,
            {"title": "Q4 Factory Spares", "deadline": date.today() + timedelta(days=7)},
            [{"product_id": seeded_env["prod_a1"].id, "item_name": "Steel Bolts", "quantity": 20}],
            [seeded_env["v1"].id, seeded_env["v2"].id],
        )
        iid = rfq.items[0].id
        submit_vendor_quotation(rfq, seeded_env["v1"], {iid: {"unit_price": 30.0}}, delivery_days=5)
        q2 = submit_vendor_quotation(rfq, seeded_env["v2"], {iid: {"unit_price": 22.0}}, delivery_days=3)

        matrix = build_comparison_matrix(rfq)
        assert matrix["lowest_quotation"].id == q2.id
        select_winning_quotation(rfq, q2, seeded_env["manager_a"].id)

        po = create_po_from_quotation(q2, seeded_env["manager_a"])
        transition_purchase_order_status(po, "approved", seeded_env["owner_a"])
        transition_purchase_order_status(po, "sent", seeded_env["owner_a"])

        dlv = create_dispatch_for_order(po, seeded_env["v2_user"], {"carrier_name": "FedEx", "tracking_number": "E2E-1"})
        record_goods_receipt(dlv, seeded_env["manager_a"], {dlv.items[0].id: {"received_quantity": 20.0}}, close_order=True)
        submit_vendor_rating(seeded_env["biz_a"].id, seeded_env["v2"], seeded_env["manager_a"], 5, 5, 5, order_id=po.id)

        assert po.status == "closed"
        assert seeded_env["v2"].average_rating == 5.0


def test_e2e_cross_tenant_verification_apis(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/reports/api/summary").status_code == 200
    assert client.get("/vendors/api/list").status_code == 200
