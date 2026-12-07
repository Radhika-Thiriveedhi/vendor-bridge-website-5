"""Product category creation and management routes."""

from flask import Blueprint, abort, flash, jsonify, redirect, url_for
from flask_login import current_user, login_required

from extensions import db
from app.forms.product_forms import CategoryForm
from app.models.category import Category
from app.utils.permissions import get_current_business
from app.utils.validators import slugify_text

bp = Blueprint("categories", __name__, url_prefix="/categories")


@bp.route("/", methods=["GET", "POST"])
@login_required
def manage_categories():
    """Create a product category scoped to the business (or global for admin)."""
    if current_user.role not in ("business_owner", "purchase_manager", "admin"):
        abort(403)
    business = get_current_business()
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        cat = Category(
            business_id=business.id if business else None,
            name=name,
            slug=slugify_text(name),
            description=(form.description.data or "").strip() or None,
        )
        db.session.add(cat)
        db.session.commit()
        flash(f"Category '{cat.name}' created.", "success")
    return redirect(url_for("products.product_list"))


@bp.route("/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    """Remove an empty business-scoped category."""
    cat = db.session.get(Category, category_id)
    if not cat:
        abort(404)
    business = get_current_business()
    if current_user.role != "admin" and (not business or cat.business_id != business.id):
        abort(403)
    if cat.products.count() > 0:
        flash("Cannot delete a category that still has assigned products.", "warning")
    else:
        db.session.delete(cat)
        db.session.commit()
        flash("Category deleted.", "info")
    return redirect(url_for("products.product_list"))


@bp.route("/api/list")
@login_required
def api_list():
    """Return JSON list of product categories scoped to the current business."""
    business = get_current_business()
    if business:
        cats = Category.query.filter_by(business_id=business.id).order_by(Category.name.asc()).all()
    elif current_user.role == "admin":
        cats = Category.query.order_by(Category.name.asc()).all()
    else:
        cats = []
    return jsonify([{"id": c.id, "name": c.name, "slug": c.slug} for c in cats])
