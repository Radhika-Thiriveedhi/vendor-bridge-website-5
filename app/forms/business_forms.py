"""Business profile and team member management forms."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional


class BusinessEditForm(FlaskForm):
    """Edit buyer organization profile details."""

    business_name = StringField("Business Name", validators=[DataRequired(), Length(min=2, max=160)])
    legal_name = StringField("Legal Entity Name", validators=[Optional(), Length(max=180)])
    registration_number = StringField("Registration / CIN", validators=[Optional(), Length(max=80)])
    tax_id = StringField("Tax ID / GSTIN / EIN", validators=[Optional(), Length(max=80)])
    industry = StringField("Industry", validators=[Optional(), Length(max=100)])
    email = StringField("Procurement Email", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    website = StringField("Website", validators=[Optional(), Length(max=200)])
    address = TextAreaField("Billing / Shipping Address", validators=[Optional(), Length(max=500)])
    city = StringField("City", validators=[Optional(), Length(max=100)])
    country = StringField("Country", validators=[Optional(), Length(max=100)])
    currency = SelectField(
        "Default Currency",
        choices=[("USD", "USD ($)"), ("INR", "INR (₹)"), ("EUR", "EUR (€)"), ("GBP", "GBP (£)")],
    )
    document = FileField(
        "Compliance Document",
        validators=[Optional(), FileAllowed(["pdf", "png", "jpg", "jpeg", "doc", "docx"], "Documents only.")],
    )
    submit = SubmitField("Update Business Profile")


class BusinessMemberForm(FlaskForm):
    """Invite or add a Purchase Manager or co-owner to the business."""

    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Work Email", validators=[DataRequired(), Email(), Length(max=160)])
    role = SelectField(
        "Role",
        choices=[("purchase_manager", "Purchase Manager"), ("business_owner", "Business Owner")],
        default="purchase_manager",
    )
    department = StringField("Department", validators=[Optional(), Length(max=100)], default="Procurement")
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    password = PasswordField("Initial Password", validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField("Add Team Member")
