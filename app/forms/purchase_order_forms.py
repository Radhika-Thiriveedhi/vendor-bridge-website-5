"""Purchase Order creation, editing, and approval decision forms."""

from flask_wtf import FlaskForm
from wtforms import DateField, FloatField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class PurchaseOrderForm(FlaskForm):
    """Purchase order header fields."""

    title = StringField("Order Title", validators=[DataRequired(), Length(min=3, max=200)])
    vendor_id = SelectField("Vendor / Supplier", coerce=int, validators=[DataRequired()])
    expected_delivery_date = DateField("Expected Delivery Date", validators=[Optional()])
    payment_terms = StringField("Payment Terms", validators=[Optional(), Length(max=100)], default="Net 30")
    shipping_address = TextAreaField("Shipping Address", validators=[Optional(), Length(max=500)])
    tax_rate = FloatField("Tax Rate (%)", validators=[Optional(), NumberRange(min=0, max=100)], default=0.0)
    discount_amount = FloatField("Discount Amount", validators=[Optional(), NumberRange(min=0)], default=0.0)
    shipping_cost = FloatField("Shipping Cost", validators=[Optional(), NumberRange(min=0)], default=0.0)
    notes = TextAreaField("Order Instructions", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save Purchase Order")


class PurchaseOrderDecisionForm(FlaskForm):
    """Approval / rejection note form for Purchase Orders."""

    approval_notes = TextAreaField("Approval / Rejection Notes", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Confirm Decision")
