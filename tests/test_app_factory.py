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
