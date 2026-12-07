"""Product catalog, categories, and product isolation tests."""

from app.models import Category, Product
from tests.conftest import login_as


def test_create_category_and_product(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    cat_resp = client.post(
        "/categories/",
        data={"name": "Electrical Motors", "description": "AC/DC industrial motors"},
        follow_redirects=True,
    )
    assert cat_resp.status_code == 200
    assert b"Electrical Motors" in cat_resp.data

    with app.app_context():
        cat = Category.query.filter_by(name="Electrical Motors").first()
        assert cat is not None

    prod_resp = client.post(
        "/products/add",
        data={
            "sku": "MTR-300",
            "name": "3HP Induction Motor",
            "category_id": cat.id,
            "vendor_id": seeded_env["v1"].id,
            "unit_of_measure": "pcs",
            "reference_price": 240.0,
            "min_order_qty": 2,
            "description": "High efficiency IE3 motor",
            "is_active": "y",
        },
        follow_redirects=True,
    )
    assert prod_resp.status_code == 200
    assert b"3HP Induction Motor" in prod_resp.data

    api_resp = client.get("/products/api/list")
    assert api_resp.status_code == 200
    skus = [row["sku"] for row in api_resp.get_json()]
    assert "MTR-300" in skus


def test_business_b_cannot_edit_business_a_product(client, seeded_env):
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    resp = client.get(f"/products/{seeded_env['prod_a1'].id}/edit")
    assert resp.status_code == 403


def test_product_edit_toggle_and_api_list(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    pid = seeded_env["prod_a1"].id
    edit_resp = client.post(
        f"/products/{pid}/edit",
        data={
            "name": "Stainless Steel Bolts",
            "sku": "SKU-A1-SS",
            "category_id": seeded_env["cat_a"].id,
            "vendor_id": seeded_env["v1"].id,
            "unit_of_measure": "box",
            "reference_price": "28.50",
            "is_active": "y",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Stainless Steel Bolts" in edit_resp.data

    assert client.post(f"/products/{pid}/toggle", follow_redirects=True).status_code == 200
    with app.app_context():
        assert Product.query.filter_by(id=pid).first().is_active is False


def test_products_api_list_scoped_to_business(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    res_a = client.get("/products/api/list")
    assert res_a.status_code == 200 and len(res_a.get_json()) >= 1

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    res_b = client.get("/products/api/list")
    assert res_b.status_code == 200 and res_b.get_json() == []


def test_category_delete_blocks_populated_or_foreign_category(client, app, seeded_env):
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.post(f"/categories/{seeded_env['cat_a'].id}/delete").status_code == 403

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    pop_resp = client.post(f"/categories/{seeded_env['cat_a'].id}/delete", follow_redirects=True)
    assert pop_resp.status_code == 200
    assert b"still has assigned products" in pop_resp.data


def test_empty_category_can_be_created_and_deleted(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    client.post("/categories/", data={"name": "Disposable Gear", "description": "Temp"}, follow_redirects=True)
    with app.app_context():
        cat = Category.query.filter_by(slug="disposable-gear").first()
        assert cat is not None
        cat_id = cat.id
    del_resp = client.post(f"/categories/{cat_id}/delete", follow_redirects=True)
    assert del_resp.status_code == 200
    with app.app_context():
        assert Category.query.filter_by(id=cat_id).first() is None


def test_product_details_and_cross_tenant_view_guard(client, seeded_env):
    pid = seeded_env["prod_a1"].id
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get(f"/products/{pid}").status_code == 200

    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.get(f"/products/{pid}").status_code == 403


def test_product_missing_id_returns_404(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/products/999999").status_code == 404
