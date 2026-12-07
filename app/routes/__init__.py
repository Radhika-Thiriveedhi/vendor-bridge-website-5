"""Blueprint registration helper for VendorBridge."""

from app.routes.admin_routes import bp as admin_bp
from app.routes.auth_routes import bp as auth_bp
from app.routes.business_routes import bp as business_bp
from app.routes.category_routes import bp as category_bp
from app.routes.comparison_routes import bp as comparison_bp
from app.routes.dashboard_routes import bp as dashboard_bp
from app.routes.delivery_routes import bp as delivery_bp
from app.routes.member_routes import bp as member_bp
from app.routes.notification_routes import bp as notification_bp
from app.routes.product_routes import bp as product_bp
from app.routes.purchase_order_routes import bp as purchase_order_bp
from app.routes.quotation_request_routes import bp as rfq_bp
from app.routes.quotation_routes import bp as quotation_bp
from app.routes.rating_routes import bp as rating_bp
from app.routes.report_routes import bp as report_bp
from app.routes.vendor_routes import bp as vendor_bp


def register_blueprints(app) -> None:
    """Register all 16 modular domain blueprints on the Flask application."""
    for blueprint in (
        auth_bp,
        dashboard_bp,
        business_bp,
        member_bp,
        vendor_bp,
        product_bp,
        category_bp,
        rfq_bp,
        quotation_bp,
        comparison_bp,
        purchase_order_bp,
        delivery_bp,
        rating_bp,
        report_bp,
        notification_bp,
        admin_bp,
    ):
        app.register_blueprint(blueprint)
