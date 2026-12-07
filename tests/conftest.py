"""Shared pytest fixtures for isolated multi-role, multi-tenant VendorBridge tests."""

import os
import shutil
import pytest

from app import create_app
from extensions import db
from app.models import Business, BusinessMember, BusinessVendor, Category, Product, User, Vendor


@pytest.fixture()
def app():
    """Create a fresh TestingConfig Flask application with an in-memory SQLite DB."""
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
    for folder in (application.config.get("UPLOAD_FOLDER"), application.config.get("EXPORT_FOLDER")):
        if folder and os.path.exists(folder):
            shutil.rmtree(folder, ignore_errors=True)


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def seeded_env(app):
    """Create two isolated businesses, manager, two vendors, admin, and catalog items."""
    pw = "TestPass#2026"
    admin = User(name="Admin User", email="admin@example.com", role="admin")
    admin.set_password(pw)

    owner_a = User(name="Owner Alpha", email="ownera@example.com", role="business_owner")
    owner_a.set_password(pw)
    manager_a = User(name="Manager Alpha", email="managera@example.com", role="purchase_manager")
    manager_a.set_password(pw)

    owner_b = User(name="Owner Beta", email="ownerb@example.com", role="business_owner")
    owner_b.set_password(pw)

    v1_user = User(name="Vendor One", email="vendor1@example.com", role="vendor")
    v1_user.set_password(pw)
    v2_user = User(name="Vendor Two", email="vendor2@example.com", role="vendor")
    v2_user.set_password(pw)
    v3_user = User(name="Vendor Three", email="vendor3@example.com", role="vendor")
    v3_user.set_password(pw)

    db.session.add_all([admin, owner_a, manager_a, owner_b, v1_user, v2_user, v3_user])
    db.session.flush()

    biz_a = Business(business_name="Alpha Manufacturing", email="alpha@example.com", owner_id=owner_a.id, currency="USD")
    biz_b = Business(business_name="Beta Logistics", email="beta@example.com", owner_id=owner_b.id, currency="USD")
    db.session.add_all([biz_a, biz_b])
    db.session.flush()

    db.session.add_all([
        BusinessMember(business_id=biz_a.id, user_id=owner_a.id, role="business_owner", status="active", invited_by=owner_a.id),
        BusinessMember(business_id=biz_a.id, user_id=manager_a.id, role="purchase_manager", status="active", invited_by=owner_a.id),
        BusinessMember(business_id=biz_b.id, user_id=owner_b.id, role="business_owner", status="active", invited_by=owner_b.id),
    ])

    v1 = Vendor(user_id=v1_user.id, business_name="Supplier One", email="vendor1@example.com", status="active", is_verified=True, lead_time_days=5)
    v2 = Vendor(user_id=v2_user.id, business_name="Supplier Two", email="vendor2@example.com", status="active", is_verified=True, lead_time_days=3)
    v3 = Vendor(user_id=v3_user.id, business_name="Supplier Three", email="vendor3@example.com", status="active", is_verified=True, lead_time_days=8)
    db.session.add_all([v1, v2, v3])
    db.session.flush()

    db.session.add_all([
        BusinessVendor(business_id=biz_a.id, vendor_id=v1.id, is_preferred=True),
        BusinessVendor(business_id=biz_a.id, vendor_id=v2.id),
        BusinessVendor(business_id=biz_b.id, vendor_id=v1.id),
    ])

    cat_a = Category(business_id=biz_a.id, name="Raw Materials", slug="raw-materials")
    db.session.add(cat_a)
    db.session.flush()

    prod_a1 = Product(business_id=biz_a.id, vendor_id=v1.id, category_id=cat_a.id, sku="SKU-A1", name="Steel Bolts", unit_of_measure="box", reference_price=25.0)
    prod_a2 = Product(business_id=biz_a.id, vendor_id=v2.id, category_id=cat_a.id, sku="SKU-A2", name="Export Cartons", unit_of_measure="pcs", reference_price=4.0)
    db.session.add_all([prod_a1, prod_a2])
    db.session.commit()

    return {
        "password": pw,
        "admin": admin,
        "owner_a": owner_a,
        "manager_a": manager_a,
        "owner_b": owner_b,
        "v1_user": v1_user,
        "v2_user": v2_user,
        "v3_user": v3_user,
        "biz_a": biz_a,
        "biz_b": biz_b,
        "v1": v1,
        "v2": v2,
        "v3": v3,
        "cat_a": cat_a,
        "prod_a1": prod_a1,
        "prod_a2": prod_a2,
    }


def login_as(client, email: str, password: str):
    """Ensure clean session switch and sign in via POST /auth/login."""
    client.get("/auth/logout", follow_redirects=False)
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )
