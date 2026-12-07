"""Authentication, registration, password reset, and user profile forms."""

from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional


class LoginForm(FlaskForm):
    """User sign-in form."""

    email = StringField("Work Email", validators=[DataRequired(), Email(), Length(max=160)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")


class BusinessRegisterForm(FlaskForm):
    """New buyer organization and Business Owner registration form."""

    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Work Email", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    job_title = StringField("Job Title", validators=[Optional(), Length(max=100)], default="Founder / Owner")
    business_name = StringField("Business / Company Name", validators=[DataRequired(), Length(min=2, max=160)])
    industry = StringField("Industry", validators=[Optional(), Length(max=100)])
    city = StringField("City", validators=[Optional(), Length(max=100)])
    country = StringField("Country", validators=[Optional(), Length(max=100)], default="India")
    currency = SelectField(
        "Operating Currency",
        choices=[("USD", "USD ($)"), ("INR", "INR (₹)"), ("EUR", "EUR (€)"), ("GBP", "GBP (£)")],
        default="USD",
    )
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create Business Account")


class VendorRegisterForm(FlaskForm):
    """Supplier self-registration form creating both User and Vendor profile."""

    name = StringField("Primary Contact Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Business Email", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Contact Phone", validators=[Optional(), Length(max=40)])
    business_name = StringField("Supplier / Company Name", validators=[DataRequired(), Length(min=2, max=160)])
    category_focus = StringField("Primary Supply Category", validators=[Optional(), Length(max=140)])
    city = StringField("City", validators=[Optional(), Length(max=100)])
    country = StringField("Country", validators=[Optional(), Length(max=100)], default="India")
    payment_terms = StringField("Standard Payment Terms", validators=[Optional(), Length(max=80)], default="Net 30")
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Register as Vendor")


class ForgotPasswordForm(FlaskForm):
    """Password recovery request form."""

    email = StringField("Registered Email", validators=[DataRequired(), Email(), Length(max=160)])
    new_password = PasswordField("New Password", validators=[Optional(), Length(min=6, max=128)])
    submit = SubmitField("Reset Password")


class ProfileEditForm(FlaskForm):
    """User personal profile update form."""

    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField("Phone", validators=[Optional(), Length(max=40)])
    job_title = StringField("Job Title", validators=[Optional(), Length(max=100)])
    current_password = PasswordField("Current Password (to change password)", validators=[Optional()])
    new_password = PasswordField("New Password", validators=[Optional(), Length(min=6, max=128)])
    submit = SubmitField("Save Profile")
