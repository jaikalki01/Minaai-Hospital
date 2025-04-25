from wtforms.fields.datetime import DateTimeField
from wtforms.fields.numeric import IntegerField
from wtforms.fields.simple import TextAreaField, BooleanField, HiddenField
from wtforms.validators import DataRequired, Length, ValidationError, NumberRange, InputRequired, Regexp, URL

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, DateField, FloatField,FileField
from wtforms.validators import DataRequired, Email, ValidationError
from apps.common.models import *  # Your User model
import uuid
import re
from wtforms.validators import Optional
# from apps.authentication.util import *
from datetime import datetime
from wtforms_sqlalchemy.fields import QuerySelectMultipleField


class PinForm(FlaskForm):
    pin = PasswordField('Enter your 6-digit PIN', validators=[
        DataRequired(),
        Length(min=6, max=6, message="PIN must be exactly 6 digits."),
        Regexp('^\d{6}$', message="PIN must be numeric and exactly 6 digits.")
    ])

    def validate_pin(self, field):
        # Check if the new pin matches any previous pin for the user
        existing_pin = UserPin.query.filter_by(pin_hash=hash_pin(field.data)).first()
        if existing_pin:
            raise ValidationError('This PIN has already been used, please choose a different one.')

    submit = SubmitField('Submit')


class UserContactForm(FlaskForm):
    firstName = StringField('First Name', validators=[DataRequired(), Length(max=50)])
    middleName = StringField('Middle Name', validators=[Length(max=50)])
    lastName = StringField('Last Name', validators=[DataRequired(), Length(max=50)])
    dob = DateField('Date of Birth', format='%Y-%m-%d', validators=[DataRequired()])
    address = StringField('Address', validators=[DataRequired(), Length(max=255)])
    city = StringField('City', validators=[DataRequired(), Length(max=50)])
    state = StringField('State', validators=[DataRequired(), Length(max=50)])
    pincode = StringField('Pincode', validators=[DataRequired(), Length(min=6, max=6)])
    business_name = StringField('Division Name', validators=[DataRequired(), Length(max=250)])
    # b_markup_percentage = FloatField('B2B Markup Percentage PayIn',
    #                                 validators=[InputRequired(), NumberRange(min=0.0, max=100.0)])
    # c_markup_percentage = FloatField('Business Markup Percentage PayIn',
    #                                 validators=[InputRequired(), NumberRange(min=0.0, max=100.0)])
    # b_markup_percentage_payout = FloatField('B2B Markup Percentage PayOut',
    #                                 validators=[InputRequired(), NumberRange(min=0.0, max=100.0)])
    # c_markup_percentage_payout = FloatField('Business Markup Percentage PayOut',
    #                                validators=[InputRequired(), NumberRange(min=0.0, max=100.0)])
    gender = SelectField('Gender', choices=[('Male', 'Male'), ('Female', 'Female'), ('Transgender', 'Transgender')],
                         validators=[DataRequired()])
    submit = SubmitField('Add Details')

    def validate_dob(form, field):
        today = datetime.today().date()
        age = today.year - field.data.year - ((today.month, today.day) < (field.data.month, field.data.day))
        if age < 18:
            raise ValidationError('You must be at least 18 years old.')


class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    mobile = StringField('Mobile', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

    access = SelectField('Access Level', choices=[(1, 'Super Admin'), (4, 'Employee')],
                         coerce=int, validators=[DataRequired()])
    b2b_user = SelectField('Keep Blank', choices=[], coerce=str, validators=[Optional()])

    submit = SubmitField('Register')

    def __init__(self, user=None, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)

        # Fetch all B2B users and populate the choices dynamically
        b2b_users = Users.query.filter_by(access=ACCESS['b2b']).all()

        # Add "None" as the default option
        self.b2b_user.choices = [('', '')] + [(user.user_token, user.username) for user in b2b_users]

        if user:
            self.username.data = user.username
            self.email.data = user.email
            self.mobile.data = user.mobile
            self.access.data = user.access
            self.b2b_user.data = user.ref if user.ref else ''

    """def __init__(self, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)

        # Fetch all B2B users and populate the choices dynamically
        #with app.app_context():
        b2b_users = Users.query.filter_by(access=ACCESS['b2b']).all()

        # Add "None" as the default option
        self.b2b_user.choices = [('', '')] + [(user.user_token, user.username) for user in b2b_users]"""

    # Custom validation methods for uniqueness
    def validate_username(self, username):
        if Users.query.filter_by(username=username.data).first():
            raise ValidationError('This username is already in use.')

    def validate_email(self, email):
        if Users.query.filter_by(email=email.data).first():
            raise ValidationError('This email is already in use.')

    def validate_mobile(self, mobile):
        mobile_data = mobile.data
        # Check for uniqueness
        if Users.query.filter_by(mobile=mobile_data).first():
            raise ValidationError('This mobile number is already registered.')
        # Check for exactly 10 digits
        if len(mobile_data) != 10 or not mobile_data.isdigit():
            raise ValidationError('Mobile number must be exactly 10 digits.')

    def validate_password(self, password):
        password_data = password.data
        if len(password_data) < 6:
            raise ValidationError('Password must be at least 6 characters long.')
        if not re.search(r"[A-Za-z]", password_data):
            raise ValidationError('Password must contain at least one letter.')
        if not re.search(r"[0-9]", password_data):
            raise ValidationError('Password must contain at least one number.')
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password_data):
            raise ValidationError('Password must contain at least one special character.')


class EditForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    mobile = StringField('Mobile', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

    access = SelectField('Access Level', choices=[(1, 'Super Admin'), (4, 'Employee')],
                         coerce=int, validators=[DataRequired()])
    b2b_user = SelectField('B2B User', choices=[], coerce=str, validators=[Optional()])

    submit = SubmitField('Register')

    def __init__(self, user=None, *args, **kwargs):
        super(EditForm, self).__init__(*args, **kwargs)

        # Fetch all B2B users and populate the choices dynamically
        b2b_users = Users.query.filter_by(access=ACCESS['b2b']).all()

        # Add "None" as the default option
        self.b2b_user.choices = [('', '')] + [(user.user_token, user.username) for user in b2b_users]

        if user:
            self.username.data = user.username
            self.email.data = user.email
            self.mobile.data = user.mobile
            self.access.data = user.access
            self.b2b_user.data = user.ref if user.ref else ''

    """def __init__(self, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)

        # Fetch all B2B users and populate the choices dynamically
        #with app.app_context():
        b2b_users = Users.query.filter_by(access=ACCESS['b2b']).all()

        # Add "None" as the default option
        self.b2b_user.choices = [('', '')] + [(user.user_token, user.username) for user in b2b_users]"""

    # Custom validation methods for uniqueness

    def validate_mobile(self, mobile):
        mobile_data = mobile.data
        # Check for uniqueness

        # Check for exactly 10 digits
        if len(mobile_data) != 10 or not mobile_data.isdigit():
            raise ValidationError('Mobile number must be exactly 10 digits.')

    def validate_password(self, password):
        password_data = password.data
        if len(password_data) < 6:
            raise ValidationError('Password must be at least 6 characters long.')
        if not re.search(r"[A-Za-z]", password_data):
            raise ValidationError('Password must contain at least one letter.')
        if not re.search(r"[0-9]", password_data):
            raise ValidationError('Password must contain at least one number.')
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password_data):
            raise ValidationError('Password must contain at least one special character.')


class PasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[Optional()])
    submit = SubmitField('Update Password')

    def validate_password(self, password):
        password_data = password.data
        if len(password_data) < 6:
            raise ValidationError('Password must be at least 6 characters long.')
        if not re.search(r"[A-Za-z]", password_data):
            raise ValidationError('Password must contain at least one letter.')
        if not re.search(r"[0-9]", password_data):
            raise ValidationError('Password must contain at least one number.')
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password_data):
            raise ValidationError('Password must contain at least one special character.')


class UserDetailsForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    mobile = StringField('Mobile', validators=[DataRequired()])
    access = SelectField('Access Level', choices=[(1, 'Super Admin'), (4, 'Employee')],
                         coerce=int, validators=[DataRequired()])
    submit = SubmitField('Update Details')


class CreateUserForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(),
        Length(max=10, message="Username must be less than 10 characters"),
        Regexp('^[a-z]+$',
               message="Username can only contain lowercase letters (a-z) with no numbers or special characters.")
    ])
    password = PasswordField('Password', validators=[DataRequired()])


class AssignPermissionForm(FlaskForm):
    role_id = SelectField('Role', coerce=int, validators=[DataRequired()])
    permission_id = SelectField('Permission', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Assign Permission')


class RoleForm(FlaskForm):
    name = StringField('Role Name', validators=[DataRequired()])
    submit = SubmitField('Create Role')


# Form to create a new permission
class PermissionForm(FlaskForm):
    names = StringField('Permission Name', validators=[DataRequired()])
    submit = SubmitField('Create Permission')


# Form to assign a role to a user
class AssignRoleForm(FlaskForm):
    user_id = SelectField('User', coerce=int, validators=[DataRequired()])
    role_id = SelectField('Role', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Assign Role')


# Admin forms start from here
class DoctorForm(FlaskForm):
    name = StringField('Doctor Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    degree = StringField('Degree', validators=[DataRequired()])
    speciality = StringField('Speciality', validators=[DataRequired()])
    experience = IntegerField('Experience (years)', validators=[DataRequired()])
    description = TextAreaField('Description')
    department_id = SelectField('Select Department', coerce=int, validators=[DataRequired()])  # ✅ Corrected
    submit = SubmitField('Submit')

    def __init__(self, *args, **kwargs):
        super(DoctorForm, self).__init__(*args, **kwargs)
        self.department_id.choices = [(dept.id, dept.category) for dept in
                                      Department.query.all()]  # ✅ Populate departments correctly


class DoctorMetadataForm(FlaskForm):
    main_title = StringField('Main Title', validators=[DataRequired()])
    meta_description = StringField('Meta Description', validators=[DataRequired()])
    meta_keywords = StringField('Meta Keywords', validators=[DataRequired()])
    og_title = StringField('OG Title', validators=[DataRequired()])
    og_description = StringField('OG Description', validators=[DataRequired()])
    og_image = StringField('OG Image URL')
    twitter_title = StringField('Twitter Title')
    twitter_description = StringField('Twitter Description')
    canonical_url = StringField('Canonical URL')
    submit = SubmitField('Save Metadata')


class DepartmentForm(FlaskForm):
    category = StringField('Department Category', validators=[DataRequired(), Length(min=2, max=64)])
    description = TextAreaField('Description', validators=[Length(max=256)])
    submit = SubmitField('Save')
    edit = SubmitField('Edit')


class TestimonialForm(FlaskForm):
    patient_name = StringField('Patient Name', validators=[DataRequired()])
    feedback = TextAreaField('Feedback', validators=[DataRequired(), Length(min=10, max=500)])
    rating = IntegerField('Rating (1-5)', validators=[DataRequired(), NumberRange(min=1, max=5)])
    submit = SubmitField('Submit')


class AppointmentForm(FlaskForm):
    department_id = SelectField('Department', coerce=int, validators=[DataRequired()])
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    visited_before = BooleanField('Visited Before')
    date = DateTimeField('Appointment Date', format='%Y-%m-%d %H:%M', validators=[DataRequired()])
    patient_name = StringField('Patient Name', validators=[DataRequired()])
    patient_email = StringField('Patient Email', validators=[DataRequired(), Email()])
    patient_phone = StringField('Patient Phone', validators=[DataRequired()])
    message = StringField('Message')
    submit = SubmitField('Book Appointment')


class CashlessForm(FlaskForm):
    company_name = StringField('Cashless Name', validators=[DataRequired()])
    links = StringField('links', validators=[DataRequired()])
    description = TextAreaField('Description')
    submit = SubmitField('Submit')

class BlogForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    banner_image = FileField('Banner Image', validators=[Optional()])
    content1 = TextAreaField('Content', validators=[DataRequired()])
    normal_image1 = FileField('Normal Image', validators=[Optional()])
    content2 = TextAreaField('Content', validators=[DataRequired()])
    normal_image2 = FileField('Normal Image', validators=[Optional()])
    content3 = TextAreaField('Content', validators=[DataRequired()])
    normal_image3 = FileField('Normal Image', validators=[Optional()])
    content4 = TextAreaField('Content', validators=[DataRequired()])
    submit = SubmitField('Upload Blog')