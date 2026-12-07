"""Flask Application Factory for VendorBridge procurement platform."""

from datetime import datetime, timezone
import os
from flask import Flask, render_template
from flask_login import current_user

from config import config_by_name
from extensions import csrf, db, login_manager
from app.utils.currency import format_currency
from app.utils.validators import truncate_text


def _ensure_directories(app: Flask) -> None:
    """Create required upload, export, and instance directories if absent."""
    os.makedirs(app.instance_path, exist_ok=True)
    for sub in ("vendor_documents", "product_images", "business_documents"):
        os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], sub), exist_ok=True)
    for sub in ("quotations", "purchase_orders", "reports"):
        os.makedirs(os.path.join(app.config["EXPORT_FOLDER"], sub), exist_ok=True)


def create_app(config_name: str | None = None) -> Flask:
    """Construct and configure the VendorBridge Flask application."""
    selected = config_name or os.environ.get("FLASK_CONFIG", "development")
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
        instance_relative_config=True,
    )
    app.config.from_object(config_by_name.get(selected, config_by_name["default"]))

    _ensure_directories(app)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models before table creation & blueprint wiring
    import app.models  # noqa: F401
    from app.routes import register_blueprints

    register_blueprints(app)

    @app.template_filter("currency")
    def _currency_filter(amount, code="USD"):
        return format_currency(amount, code)

    @app.template_filter("truncate_text")
    def _truncate_filter(text, max_len=80):
        return truncate_text(text, max_len)

    @app.template_filter("status_label")
    def _status_label_filter(status):
        return (status or "").replace("_", " ").title()

    @app.context_processor
    def inject_globals():
        active_business = None
        unread_count = 0
        if getattr(current_user, "is_authenticated", False):
            active_business = current_user.get_active_business()
            unread_count = current_user.unread_notification_count
        return {
            "active_business": active_business,
            "unread_notifications": unread_count,
            "current_year": datetime.now(timezone.utc).year,
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()

    return app
