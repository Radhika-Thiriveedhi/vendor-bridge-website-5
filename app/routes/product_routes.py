"""Product catalog CRUD and vendor association routes."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from extensions import db
from app.forms.product_forms import CategoryForm, ProductForm
from app.models.category import Category
from app.models.product import Product, VendorProduct
from app.models.vendor import Vendor
from app.services.notification_service import log_activity
from app.services.vendor_service import get_vendors_for_business
from app.utils.file_handler import save_uploaded_file
from app.utils.permissions import get_current_business

bp = Blueprint("products", __name__, url_prefix="/products")


def _get_scoped_product_or_404(product_id: int, check_vendor: bool = False) -> tuple[Product, object]:
    """Fetch Product or abort 404/403 based on caller tenant scope."""
    product = db.session.get(Product, product_id)
    if not product:
        abort(404)
    business = get_current_business()
    if current_user.role in ("business_owner", "purchase_manager") and business:
        if product.business_id not in (None, business.id):
            abort(403)
    elif check_vendor and current_user.role == "vendor" and current_user.vendor_profile:
        if product.vendor_id != current_user.vendor_profile.id:
            abort(403)
    return product, business


def _populate_product_choices(form: ProductForm, business_id: int | None):
    """Populate category and vendor dropdown choices cleanly."""
    cats = Category.query.filter(
        or_(Category.business_id == business_id, Category.business_id.is_(None)) if business_id else True
    ).order_by(Category.name.asc()).all()
    form.category_id.choices = [(0, "-- Select Category --")] + [(c.id, c.name) for c in cats]

    if business_id:
        v_rows = get_vendors_for_business(business_id)
        form.vendor_id.choices = [(0, "-- Unassigned / Multi-Vendor --")] + [
            (r["vendor"].id, r["vendor"].business_name) for r in v_rows
        ]
    elif current_user.role == "vendor" and current_user.vendor_profile:
        v = current_user.vendor_profile
        form.vendor_id.choices = [(v.id, v.business_name)]
    else:
        form.vendor_id.choices = [(0, "-- None --")] + [
            (v.id, v.business_name) for v in Vendor.query.order_by(Vendor.business_name.asc()).all()
        ]


@bp.route("/")
@login_required
def product_list():
    """List products scoped to the business or vendor catalog."""
    if current_user.role not in ("business_owner", "purchase_manager", "vendor", "admin"):
        abort(403)
    business = get_current_business()
    search = request.args.get("q", "").strip()
    cat_filter = request.args.get("category_id", type=int)

    if current_user.role == "vendor" and current_user.vendor_profile:
        vendor = current_user.vendor_profile
        vp_ids = [vp.product_id for vp in VendorProduct.query.filter_by(vendor_id=vendor.id).all()]
        query = Product.query.filter(
            or_(Product.vendor_id == vendor.id, Product.id.in_(vp_ids) if vp_ids else False)
        )
    elif business:
        query = Product.query.filter(or_(Product.business_id == business.id, Product.business_id.is_(None)))
    else:
        query = Product.query

    if search:
        term = f"%{search}%"
        query = query.filter(or_(Product.name.ilike(term), Product.sku.ilike(term), Product.description.ilike(term)))
    if cat_filter:
        query = query.filter(Product.category_id == cat_filter)

    products = query.order_by(Product.name.asc()).all()
    categories = Category.query.filter(
        or_(Category.business_id == business.id, Category.business_id.is_(None)) if business else True
    ).order_by(Category.name.asc()).all()

    return render_template(
        "products/product_list.html",
        products=products,
        categories=categories,
        category_form=CategoryForm(),
        business=business,
        search=search,
        cat_filter=cat_filter,
    )


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add_product():
    """Add a product or service to the business or vendor catalog."""
    if current_user.role not in ("business_owner", "purchase_manager", "vendor", "admin"):
        abort(403)
    business = get_current_business()
    form = ProductForm()
    _populate_product_choices(form, business.id if business else None)

    if form.validate_on_submit():
        vendor_id = form.vendor_id.data if form.vendor_id.data and form.vendor_id.data > 0 else None
        if current_user.role == "vendor" and current_user.vendor_profile:
            vendor_id = current_user.vendor_profile.id

        image_path = save_uploaded_file(
            form.image.data,
            "product_images",
            allowed_extensions={"png", "jpg", "jpeg", "webp"},
        ) if form.image.data else None

        product = Product(
            business_id=business.id if business else None,
            vendor_id=vendor_id,
            category_id=form.category_id.data if form.category_id.data and form.category_id.data > 0 else None,
            sku=form.sku.data.strip().upper(),
            name=form.name.data.strip(),
            description=(form.description.data or "").strip() or None,
            unit_of_measure=form.unit_of_measure.data,
            reference_price=form.reference_price.data or 0.0,
            min_order_qty=form.min_order_qty.data or 1,
            image_path=image_path,
            is_active=bool(form.is_active.data),
        )
        db.session.add(product)
        db.session.flush()

        if vendor_id:
            db.session.add(
                VendorProduct(
                    vendor_id=vendor_id,
                    product_id=product.id,
                    vendor_sku=product.sku,
                    unit_price=product.reference_price,
                )
            )

        log_activity(
            action="product_created",
            entity_type="product",
            entity_id=product.id,
            details=f"Added product {product.sku} - {product.name}",
            user_id=current_user.id,
            business_id=business.id if business else None,
        )
        db.session.commit()
        flash(f"Product '{product.name}' added to catalog.", "success")
        return redirect(url_for("products.product_details", product_id=product.id))

    return render_template("products/add_product.html", form=form, business=business)


@bp.route("/<int:product_id>")
@login_required
def product_details(product_id):
    """View product specifications and associated vendor supply pricing."""
    product, business = _get_scoped_product_or_404(product_id)
    vendor_links = VendorProduct.query.filter_by(product_id=product.id).all()
    return render_template(
        "products/product_details.html",
        product=product,
        vendor_links=vendor_links,
        business=business,
    )


@bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    """Edit an existing catalog product or service."""
    product, business = _get_scoped_product_or_404(product_id, check_vendor=True)

    form = ProductForm(obj=product)
    _populate_product_choices(form, business.id if business else None)
    if request.method == "GET":
        form.category_id.data = product.category_id or 0
        form.vendor_id.data = product.vendor_id or 0

    if form.validate_on_submit():
        product.sku = form.sku.data.strip().upper()
        product.name = form.name.data.strip()
        product.category_id = form.category_id.data if form.category_id.data and form.category_id.data > 0 else None
        product.vendor_id = form.vendor_id.data if form.vendor_id.data and form.vendor_id.data > 0 else None
        product.unit_of_measure = form.unit_of_measure.data
        product.reference_price = form.reference_price.data or 0.0
        product.min_order_qty = form.min_order_qty.data or 1
        product.description = (form.description.data or "").strip() or None
        product.is_active = bool(form.is_active.data)

        if form.image.data:
            saved = save_uploaded_file(
                form.image.data,
                "product_images",
                allowed_extensions={"png", "jpg", "jpeg", "webp"},
            )
            if saved:
                product.image_path = saved

        db.session.commit()
        flash("Product details updated.", "success")
        return redirect(url_for("products.product_details", product_id=product.id))

    return render_template("products/edit_product.html", form=form, product=product)


@bp.route("/<int:product_id>/toggle", methods=["POST"])
@login_required
def toggle_product(product_id):
    """Toggle catalog availability for a product."""
    product = db.session.get(Product, product_id)
    if not product:
        abort(404)
    business = get_current_business()
    if business and product.business_id not in (None, business.id):
        abort(403)
    product.is_active = not product.is_active
    db.session.commit()
    flash(f"Product '{product.name}' is now {'active' if product.is_active else 'inactive'}.", "info")
    return redirect(url_for("products.product_list"))


@bp.route("/api/list")
@login_required
def api_list():
    """Return active catalog products as JSON for dynamic RFQ/PO line selectors."""
    business = get_current_business()
    if business:
        products = Product.query.filter(
            Product.is_active.is_(True),
            or_(Product.business_id == business.id, Product.business_id.is_(None)),
        ).order_by(Product.name.asc()).all()
    else:
        products = Product.query.filter_by(is_active=True).order_by(Product.name.asc()).all()
    return jsonify(
        [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "unit_of_measure": p.unit_of_measure,
                "reference_price": p.reference_price,
            }
            for p in products
        ]
    )
