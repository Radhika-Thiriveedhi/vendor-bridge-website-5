"""Delivery dispatch, goods receiving, and vendor rating forms."""

from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional


class DispatchForm(FlaskForm):
    """Vendor shipment dispatch / transit update form."""

    dispatch_date = DateField("Dispatch Date", validators=[Optional()])
    expected_delivery_date = DateField("Expected Delivery Date", validators=[Optional()])
    carrier_name = StringField("Carrier / Logistics Partner", validators=[Optional(), Length(max=120)])
    tracking_number = StringField("Tracking Number", validators=[Optional(), Length(max=100)])
    status = SelectField(
        "Delivery Status",
        choices=[
            ("scheduled", "Scheduled"),
            ("dispatched", "Dispatched"),
            ("in_transit", "In Transit"),
            ("delivered", "Delivered to Dock"),
        ],
        default="dispatched",
    )
    dispatch_notes = TextAreaField("Dispatch Notes", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Update Delivery Status")


class GoodsReceiptForm(FlaskForm):
    """Buyer receiving and inspection header form (item quantities parsed alongside)."""

    delivery_date = DateField("Actual Receipt Date", validators=[Optional()])
    receiving_notes = TextAreaField("Inspection & Discrepancy Notes", validators=[Optional(), Length(max=1000)])
    close_order = BooleanField("Close Purchase Order after recording receipt")
    submit = SubmitField("Record Goods Receipt")


class VendorRatingForm(FlaskForm):
    """Vendor performance evaluation scorecard form."""

    quality_rating = SelectField(
        "Product Quality",
        coerce=int,
        choices=[(5, "5 - Outstanding"), (4, "4 - Good"), (3, "3 - Satisfactory"), (2, "2 - Below Standard"), (1, "1 - Poor")],
        default=5,
    )
    delivery_rating = SelectField(
        "Delivery Timeliness",
        coerce=int,
        choices=[(5, "5 - Always On Time"), (4, "4 - Reliable"), (3, "3 - Minor Delay"), (2, "2 - Late"), (1, "1 - Very Late")],
        default=5,
    )
    communication_rating = SelectField(
        "Communication & Support",
        coerce=int,
        choices=[(5, "5 - Proactive"), (4, "4 - Responsive"), (3, "3 - Adequate"), (2, "2 - Slow"), (1, "1 - Unresponsive")],
        default=5,
    )
    order_id = SelectField("Related Purchase Order (Optional)", coerce=int, validators=[Optional()])
    feedback = TextAreaField("Performance Feedback", validators=[DataRequired(), Length(min=4, max=2000)])
    submit = SubmitField("Submit Evaluation")
