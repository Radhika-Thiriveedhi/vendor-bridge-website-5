"""Business profile, team member invitations, and multi-tenant isolation tests."""

from app.models import BusinessMember, User
from tests.conftest import login_as


def test_owner_can_edit_business_and_add_purchase_manager(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])

    edit_resp = client.post(
        "/business/edit",
        data={
            "business_name": "Alpha Manufacturing Ltd",
            "email": "alpha@example.com",
            "city": "Hyderabad",
            "country": "India",
            "currency": "USD",
            "tax_id": "36TAX9988",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Alpha Manufacturing Ltd" in edit_resp.data

    invite_resp = client.post(
        "/business/members/",
        data={
            "name": "Neha Buyer",
            "email": "neha@alpha.example.com",
            "role": "purchase_manager",
            "department": "Strategic Sourcing",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    assert invite_resp.status_code == 200
    assert b"Neha Buyer" in invite_resp.data
    with app.app_context():
        u = User.query.filter_by(email="neha@alpha.example.com").first()
        assert u is not None and u.role == "purchase_manager"
        m = BusinessMember.query.filter_by(user_id=u.id).first()
        assert m is not None and m.business_id == seeded_env["biz_a"].id


def test_owner_cannot_toggle_other_business_member(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    with app.app_context():
        beta_member = BusinessMember.query.filter_by(business_id=seeded_env["biz_b"].id).first()
    resp = client.post(f"/business/members/{beta_member.id}/toggle")
    assert resp.status_code == 403


def test_purchase_manager_cannot_access_member_management(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/business/members/").status_code == 403


def test_manager_can_view_business_profile_but_cannot_edit(client, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/business/").status_code == 200
    assert client.get("/business/edit").status_code == 403
    assert client.post("/business/edit", data={"business_name": "Hack", "email": "x@x.com"}).status_code == 403


def test_vendor_cannot_access_buyer_business_profile(client, seeded_env):
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/business/").status_code == 403


def test_member_invite_duplicate_email_warning_and_self_toggle_guard(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    dup = client.post(
        "/business/members/",
        data={
            "name": "Existing Manager",
            "email": seeded_env["manager_a"].email,
            "role": "purchase_manager",
            "department": "Ops",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    assert dup.status_code == 200
    assert b"already exists" in dup.data


def test_owner_cannot_deactivate_own_membership(client, app, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    with app.app_context():
        owner_member = BusinessMember.query.filter_by(business_id=seeded_env["biz_a"].id, user_id=seeded_env["owner_a"].id).first()
    resp = client.post(f"/business/members/{owner_member.id}/toggle", follow_redirects=True)
    assert resp.status_code == 200
    assert b"cannot deactivate your own" in resp.data
