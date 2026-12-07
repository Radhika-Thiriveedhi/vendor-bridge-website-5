"""Tests for Flask application factory, template filters, security headers, and error pages."""

from config import Config, ProductionConfig, TestingConfig, config_by_name


def test_config_classes_and_jinja_filters(app):
    assert Config.APP_VERSION == "1.2.0"
    assert Config.DEFAULT_PAGE_SIZE == 25
    assert TestingConfig.TESTING is True
    assert ProductionConfig.DEBUG is False
    assert config_by_name["testing"] is TestingConfig

    assert app.jinja_env.filters["currency"](1000.0, "USD") == "$1,000.00"
    assert app.jinja_env.filters["status_label"]("pending_approval") == "Pending Approval"
    assert app.jinja_env.filters["truncate_text"]("VendorBridge Platform", 10) == "VendorB..."


def test_security_response_headers_and_cookie_flags(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "geolocation=()" in (res.headers.get("Permissions-Policy") or "")
    assert Config.SESSION_COOKIE_HTTPONLY is True
    assert Config.SESSION_COOKIE_SAMESITE == "Lax"


def test_coop_header_and_error_handlers(client, seeded_env):
    from tests.conftest import login_as

    res_404 = client.get("/nonexistent-vendorbridge-route")
    assert res_404.status_code == 404
    assert res_404.headers.get("Cross-Origin-Opener-Policy") == "same-origin"

    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    res_403 = client.get("/admin/users")
    assert res_403.status_code == 403
