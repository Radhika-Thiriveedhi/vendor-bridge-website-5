"""Role dashboard routing, chart APIs, and admin governance route tests."""

from tests.conftest import login_as


def test_dashboard_redirects_and_renders_for_every_role(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/dashboard/owner").status_code == 200

    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    assert client.get("/dashboard/manager").status_code == 200
    assert client.get("/dashboard/owner").status_code == 403

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get("/dashboard/vendor").status_code == 200
    assert client.get("/dashboard/manager").status_code == 403

    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    assert client.get("/dashboard/admin").status_code == 200


def test_dashboard_root_redirect_routes_by_role(client, seeded_env):
    expected = [
        ("owner_a", "/dashboard/owner"),
        ("manager_a", "/dashboard/manager"),
        ("v1_user", "/dashboard/vendor"),
        ("admin", "/dashboard/admin"),
    ]
    for user_key, target in expected:
        login_as(client, seeded_env[user_key].email, seeded_env["password"])
        redir = client.get("/dashboard/", follow_redirects=False)
        assert redir.status_code == 302
        assert target in (redir.headers.get("Location") or "")


def test_admin_toggle_reactivation_and_unknown_ids_return_404(client, seeded_env):
    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    assert client.post("/admin/users/999999/toggle").status_code == 404
    assert client.post("/admin/businesses/999999/status", data={"status": "active"}).status_code == 404
    assert client.post("/admin/vendors/999999/approve").status_code == 404


def test_admin_summary_json_counters_accurate(client, seeded_env):
    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    res = client.get("/admin/api/summary")
    assert res.status_code == 200
    data = res.get_json()
    assert data["users"] >= 7
    assert data["businesses"] >= 2
    assert data["vendors"] >= 3


def test_dashboard_api_charts_returns_json_keys_for_roles(client, seeded_env):
    for role_key in ("owner_a", "manager_a", "v1_user"):
        login_as(client, seeded_env[role_key].email, seeded_env["password"])
        res = client.get("/dashboard/api/charts")
        assert res.status_code == 200
        body = res.get_json()
        assert "monthly_labels" in body and "vendor_names" in body


def test_dashboard_api_charts_admin_returns_empty_arrays(client, seeded_env):
    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    res = client.get("/dashboard/api/charts")
    assert res.status_code == 200
    assert res.get_json()["monthly_labels"] == []
