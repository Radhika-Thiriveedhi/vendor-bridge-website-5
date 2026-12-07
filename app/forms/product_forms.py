"""Product and category catalog forms."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, FloatField, IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class CategoryForm(FlaskForm):
    """Create or update a procurement category."""

    name = StringField("Category Name", validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Save Category")


class ProductForm(FlaskForm):
    """Create or update a catalog product or service."""

    sku = StringField("Product Code / SKU", validators=[DataRequired(), Length(min=2, max=60)])
    name = StringField("Product / Service Name", validators=[DataRequired(), Length(min=2, max=160)])
    category_id = SelectField("Category", coerce=int, validators=[Optional()])
    vendor_id = SelectField("Primary Vendor", coerce=int, validators=[Optional()])
    unit_of_measure = SelectField(
        "Unit of Measure",
        choices=[
            ("pcs", "Pieces (pcs)"),
            ("box", "Box"),
            ("kg", "Kilogram (kg)"),
            ("liter", "Liter (L)"),
            ("meter", "Meter (m)"),
            ("pack", "Pack"),
            ("pallet", "Pallet"),
            ("service", "Service / Lot"),
        ],
        default="pcs",
    )
    reference_price = FloatField("Target / Reference Unit Price", validators=[Optional(), NumberRange(min=0)], default=0.0)
    min_order_qty = IntegerField("Minimum Order Qty", validators=[Optional(), NumberRange(min=1)], default=1)
    description = TextAreaField("Specifications", validators=[Optional(), Length(max=1500)])
    is_active = BooleanField("Active in Catalog", default=True)
    image = FileField(
        "Product Image",
        validators=[Optional(), FileAllowed(["png", "jpg", "jpeg", "webp"], "Images only.")],
    )
    submit = SubmitField("Save Product")
