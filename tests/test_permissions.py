"""Unit tests for multi-tenant permissions, isolation guards, and role decorators."""

from datetime import date, timedelta
from app.services.delivery_service import create_dispatch_for_order
from app.services.purchase_order_service import create_purchase_order
from app.services.quotation_service import create_quotation_request, submit_vendor_quotation
from app.utils.permissions import (
    can_access_vendor_profile,
    can_approve_purchase_order,
    can_edit_purchase_order,
    can_view_delivery,
    can_view_purchase_order,
    can_view_quotation,
    can_view_rfq,
    is_business_member,
)
from tests.conftest import login_as


def test_po_approval_and_edit_permissions(app, seeded_env):
    with app.app_context():
        draft_po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["manager_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Bolts", "quantity": 2, "unit_price": 10.0}],
            header_data={"title": "Draft PO", "status": "draft"},
        )
        sent_po = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Nuts", "quantity": 2, "unit_price": 10.0}],
            header_data={"title": "Sent PO", "status": "sent"},
        )
        assert can_approve_purchase_order(seeded_env["owner_a"]) is True
        assert can_approve_purchase_order(seeded_env["admin"]) is True
        assert can_approve_purchase_order(seeded_env["manager_a"]) is False
        assert can_approve_purchase_order(seeded_env["v1_user"]) is False

        assert can_edit_purchase_order(draft_po, seeded_env["manager_a"]) is True
        assert can_edit_purchase_order(draft_po, seeded_env["owner_b"]) is False
        assert can_edit_purchase_order(sent_po, seeded_env["owner_a"]) is False


def test_permissions_rfq_and_quotation_isolation(app, seeded_env):
    with app.app_context():
        rfq = create_quotation_request(
            business_id=seeded_env["biz_a"].id,
            created_by_id=seeded_env["manager_a"].id,
            header_data={"title": "Iso RFQ", "deadline": date.today() + timedelta(days=5)},
            items_data=[{"item_name": "Widget", "quantity": 5}],
            vendor_ids=[seeded_env["v1"].id],
        )
        quote = submit_vendor_quotation(rfq, seeded_env["v1"], {rfq.items[0].id: {"unit_price": 12.0}})

        assert can_view_rfq(rfq, seeded_env["owner_a"]) is True
        assert can_view_rfq(rfq, seeded_env["v1_user"]) is True
        assert can_view_rfq(rfq, seeded_env["v2_user"]) is False
        assert can_view_rfq(rfq, seeded_env["owner_b"]) is False
        assert can_view_rfq(rfq, seeded_env["admin"]) is True

        assert can_view_quotation(quote, seeded_env["manager_a"]) is True
        assert can_view_quotation(quote, seeded_env["v1_user"]) is True
        assert can_view_quotation(quote, seeded_env["v2_user"]) is False
        assert can_view_quotation(quote, seeded_env["owner_b"]) is False


def test_permissions_order_and_delivery_isolation(app, seeded_env):
    with app.app_context():
        draft = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["manager_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Plate", "quantity": 10, "unit_price": 5.0}],
            header_data={"title": "Draft Secret PO", "status": "draft"},
        )
        approved = create_purchase_order(
            business_id=seeded_env["biz_a"].id,
            created_by_user=seeded_env["owner_a"],
            vendor_id=seeded_env["v1"].id,
            items_data=[{"item_name": "Plate", "quantity": 10, "unit_price": 5.0}],
            header_data={"title": "Approved PO", "status": "approved"},
        )
        dlv = create_dispatch_for_order(approved, seeded_env["v1_user"], {"carrier_name": "FedEx"})

        # Vendor cannot view draft POs before approval/sending
        assert can_view_purchase_order(draft, seeded_env["v1_user"]) is False
        assert can_view_purchase_order(approved, seeded_env["v1_user"]) is True
        assert can_view_purchase_order(approved, seeded_env["v2_user"]) is False
        assert can_view_purchase_order(approved, seeded_env["owner_b"]) is False

        assert can_view_delivery(dlv, seeded_env["manager_a"]) is True
        assert can_view_delivery(dlv, seeded_env["v1_user"]) is True
        assert can_view_delivery(dlv, seeded_env["owner_b"]) is False


def test_permissions_membership_and_vendor_profile_access(app, seeded_env):
    with app.app_context():
        assert is_business_member(seeded_env["owner_a"], seeded_env["biz_a"].id) is True
        assert is_business_member(seeded_env["owner_a"], seeded_env["biz_b"].id) is False
        assert is_business_member(seeded_env["admin"], seeded_env["biz_b"].id) is True
        assert can_access_vendor_profile(seeded_env["v1"], seeded_env["owner_b"]) is True
        assert can_access_vendor_profile(seeded_env["v1"], seeded_env["v2_user"]) is False


def test_role_decorators_redirect_anonymous_and_forbid_wrong_role(client, seeded_env):
    # Anonymous redirects to login
    assert client.get("/admin/users").status_code == 302
    assert client.get("/business/members/").status_code == 302
    assert client.get("/quotations/received").status_code == 302

    # Vendor cannot access buyer procurement routes
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/vendors/add").status_code == 403
    assert client.get("/rfqs/create").status_code == 403

    # Manager cannot access vendor-only received RFQ portal
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/quotations/received").status_code == 403
