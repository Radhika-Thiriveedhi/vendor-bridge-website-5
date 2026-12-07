"""RFQ creation, vendor quotation submission, and comparison decision forms."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import DateField, FloatField, IntegerField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class QuotationRequestForm(FlaskForm):
    """RFQ header fields (line items and invited vendors parsed alongside)."""

    title = StringField("RFQ Title", validators=[DataRequired(), Length(min=3, max=200)])
    deadline = DateField("Submission Deadline", validators=[DataRequired()])
    required_by_date = DateField("Required Delivery Date", validators=[Optional()])
    payment_terms = StringField("Payment Terms", validators=[Optional(), Length(max=100)], default="Net 30")
    delivery_address = TextAreaField("Delivery Address", validators=[Optional(), Length(max=500)])
    description = TextAreaField("Scope & Technical Requirements", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Publish Quotation Request")


class QuotationSubmissionForm(FlaskForm):
    """Vendor quotation commercial terms header (line prices parsed alongside)."""

    delivery_days = IntegerField("Estimated Delivery (Days)", validators=[DataRequired(), NumberRange(min=1, max=365)], default=7)
    valid_until = DateField("Quotation Valid Until", validators=[Optional()])
    tax_rate = FloatField("Tax Rate (%)", validators=[Optional(), NumberRange(min=0, max=100)], default=0.0)
    discount_amount = FloatField("Discount Amount", validators=[Optional(), NumberRange(min=0)], default=0.0)
    shipping_cost = FloatField("Shipping / Freight Cost", validators=[Optional(), NumberRange(min=0)], default=0.0)
    payment_terms = StringField("Payment Terms", validators=[Optional(), Length(max=100)], default="Net 30")
    notes = TextAreaField("Commercial Notes & Warranty", validators=[Optional(), Length(max=2000)])
    attachment = FileField(
        "Quotation Sheet (PDF/Doc)",
        validators=[Optional(), FileAllowed(["pdf", "doc", "docx", "xlsx", "png", "jpg"], "Unsupported attachment.")],
    )
    submit = SubmitField("Submit Quotation")


class AwardQuotationForm(FlaskForm):
    """Form to select winning quotation during RFQ comparison."""

    quotation_id = IntegerField("Selected Quotation", validators=[DataRequired()])
    decision_notes = TextAreaField("Award Decision Rationale", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Select Winning Vendor")
