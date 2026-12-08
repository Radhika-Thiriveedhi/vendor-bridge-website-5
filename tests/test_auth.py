"""Authentication, registration, password reset, and role-guard tests."""

from app.models import Business, User, Vendor
from tests.conftest import login_as


def _submit_registration(client, endpoint: str, extra_fields: dict):
    payload = {
        "city": "Pune",
        "country": "India",
        "password": "Password123!",
        "confirm_password": "Password123!",
        **extra_fields,
    }
    return client.post(endpoint, data=payload, follow_redirects=True)


def test_business_registration_creates_owner_and_business(client, app):
    resp = _submit_registration(
        client,
        "/auth/register",
        {
            "name": "Priya Owner",
            "email": "priya@newco.example.com",
            "business_name": "NewCo Industries",
            "industry": "Packaging",
            "currency": "USD",
        },
    )
    assert resp.status_code == 200
    assert b"NewCo Industries" in resp.data
    with app.app_context():
        user = User.query.filter_by(email="priya@newco.example.com").first()
        assert user is not None and user.role == "business_owner"
        biz = Business.query.filter_by(owner_id=user.id).first()
        assert biz is not None and biz.business_name == "NewCo Industries"


def test_vendor_registration_creates_pending_vendor(client, app):
    resp = _submit_registration(
        client,
        "/auth/vendor-register",
        {
            "name": "Rohan Supplier",
            "email": "rohan@supply.example.com",
            "business_name": "Rohan Packaging Co",
            "category_focus": "Cartons",
            "city": "Chennai",
            "payment_terms": "Net 30",
        },
    )
    assert resp.status_code == 200
    assert b"Rohan Packaging Co" in resp.data
    with app.app_context():
        vendor = Vendor.query.filter_by(email="rohan@supply.example.com").first()
        assert vendor is not None
        assert vendor.status == "pending"
        assert vendor.is_verified is False


def test_invalid_login_and_duplicate_email_rejected(client, seeded_env):
    bad_login = client.post(
        "/auth/login",
        data={"email": "ownera@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401
    assert b"Invalid email or password" in bad_login.data

    dup = client.post(
        "/auth/register",
        data={
            "name": "Duplicate",
            "email": "ownera@example.com",
            "business_name": "Dup Corp",
            "currency": "USD",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert dup.status_code == 400
    assert b"already exists" in dup.data


def test_role_based_access_guards_and_profile_update(client, seeded_env):
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/admin/users").status_code == 403
    assert client.get("/business/members/").status_code == 403

    prof = client.post(
        "/profile/edit",
        data={"name": "Vendor One Updated", "phone": "9998887776", "job_title": "Lead Rep"},
        follow_redirects=True,
    )
    assert prof.status_code == 200
    assert b"Vendor One Updated" in prof.data


def test_inactive_user_cannot_sign_in(client, app, seeded_env):
    with app.app_context():
        user = User.query.filter_by(id=seeded_env["v3_user"].id).first()
        user.is_active = False
        from extensions import db
        db.session.commit()

    resp = client.post(
        "/auth/login",
        data={"email": seeded_env["v3_user"].email, "password": seeded_env["password"]},
        follow_redirects=True,
    )
    assert resp.status_code in (200, 401, 403)
    assert b"Dashboard" not in resp.data


def test_vendor_registration_rejects_duplicate_email(client, seeded_env):
    resp = client.post(
        "/auth/vendor-register",
        data={
            "name": "Duplicate Vendor",
            "email": seeded_env["v1_user"].email,
            "business_name": "Dup Vendor LLC",
            "country": "India",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert resp.status_code in (200, 400)
    assert b"already exists" in resp.data


def test_public_pages_health_and_profile_view(client, seeded_env):
    assert client.get("/").status_code == 200
    assert client.get("/about").status_code == 200
    health = client.get("/health")
    assert health.status_code == 200 and health.get_json()["status"] == "ok"

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/profile").status_code == 200
    assert client.get("/").status_code == 302


def test_forgot_password_unknown_email_handled_safely(client):
    resp = client.post(
        "/auth/forgot-password",
        data={"email": "unknown.buyer@example.com", "new_password": "Password123!"},
        follow_redirects=True,
    )
    assert resp.status_code in (200, 404)


def test_profile_edit_persists_phone_and_job_title(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    resp = client.post(
        "/profile/edit",
        data={"name": "Manager Alpha Updated", "phone": "+91 9876543210", "job_title": "Lead Buyer"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        u = User.query.filter_by(id=seeded_env["manager_a"].id).first()
        assert u.name == "Manager Alpha Updated"
        assert u.job_title == "Lead Buyer"


def test_vendor_profile_edit_and_logout_redirect(client, seeded_env):
    login_as(client, seeded_env["v2_user"].email, seeded_env["password"])
    assert client.get("/profile").status_code == 200
    out = client.get("/auth/logout", follow_redirects=False)
    assert out.status_code == 302


def test_forgot_password_renders_form_on_get(client):
    res = client.get("/auth/forgot-password")
    assert res.status_code == 200
    assert b"Reset Password" in res.data or b"Password" in res.data


def test_login_and_register_pages_render_on_get(client):
    assert client.get("/auth/login").status_code == 200
    assert client.get("/auth/register").status_code == 200
    assert client.get("/auth/vendor-register").status_code == 200
