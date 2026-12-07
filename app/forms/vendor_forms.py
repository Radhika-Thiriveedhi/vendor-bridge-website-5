"""Vendor and vendor contact management forms."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional


class VendorForm(FlaskForm):
    """Create or update a supplier profile."""

    business_name = StringField("Supplier Name", validators=[DataRequired(), Length(min=2, max=160)])
    registration_number = StringField("Registration Number", validators=[Optional(), Length(max=80)])
    tax_id = StringField("Tax ID / GSTIN", validators=[Optional(), Length(max=80)])
    email = StringField("Supplier Email", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    website = StringField("Website", validators=[Optional(), Length(max=200)])
    address = TextAreaField("Warehouse / Office Address", validators=[Optional(), Length(max=500)])
    city = StringField("City", validators=[Optional(), Length(max=100)])
    country = StringField("Country", validators=[Optional(), Length(max=100)], default="India")
    category_focus = StringField("Supply Categories", validators=[Optional(), Length(max=140)])
    payment_terms = StringField("Payment Terms", validators=[Optional(), Length(max=80)], default="Net 30")
    lead_time_days = IntegerField("Typical Lead Time (Days)", validators=[Optional(), NumberRange(min=1, max=365)], default=7)
    description = TextAreaField("Capabilities & Notes", validators=[Optional(), Length(max=1500)])
    status = SelectField(
        "Status",
        choices=[("active", "Active"), ("inactive", "Inactive"), ("pending", "Pending Review")],
        default="active",
    )
    is_preferred = BooleanField("Mark as Preferred Supplier")
    document = FileField(
        "Vendor Compliance / Registration Document",
        validators=[Optional(), FileAllowed(["pdf", "png", "jpg", "jpeg", "doc", "docx"], "Unsupported file format.")],
    )
    contact_name = StringField("Primary Contact Person", validators=[Optional(), Length(max=120)])
    contact_designation = StringField("Contact Designation", validators=[Optional(), Length(max=100)])
    contact_phone = StringField("Contact Phone", validators=[Optional(), Length(max=40)])
    submit = SubmitField("Save Vendor")


class VendorContactForm(FlaskForm):
    """Add a representative contact to a vendor."""

    name = StringField("Contact Name", validators=[DataRequired(), Length(min=2, max=120)])
    designation = StringField("Designation", validators=[Optional(), Length(max=100)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=160)])
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    is_primary = BooleanField("Primary Contact")
    submit = SubmitField("Add Contact")
