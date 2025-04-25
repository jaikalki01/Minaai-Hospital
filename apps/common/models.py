# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
import secrets
from enum import unique

from flask_login import UserMixin

from sqlalchemy.orm import relationship
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin

from apps import db, login_manager
from sqlalchemy import text
from apps.common.util import hash_pass, hash_pin, verify_pin
from pytz import timezone
from datetime import datetime
from slugify import slugify  # Install with: pip install python-slugify

local_tz = timezone('Asia/Kolkata')  # replace with your local timezone
time_now = datetime.now(local_tz)
get_time_now = time_now.strftime('%Y-%m-%d %H:%M:%S %Z%z')
ACCESS = {

    'super_admin': 1,

    'admin': 2,

}

user_roles = db.Table('user_roles',
                      db.Column('user_id', db.Integer, db.ForeignKey('Users.id'), primary_key=True),
                      db.Column('role_id', db.Integer, db.ForeignKey('roles.id'), primary_key=True)
                      )

# Association Table for Roles and Permissions (Defined First)
role_permissions = db.Table('role_permissions',
                            db.Column('role_id', db.Integer, db.ForeignKey('roles.id'), primary_key=True),
                            db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'), primary_key=True)
                            )


class Users(db.Model, UserMixin):
    __tablename__ = 'Users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True)
    email = db.Column(db.String(64), unique=True)
    password = db.Column(db.LargeBinary)
    mobile = db.Column(db.String(10), nullable=False)
    access = db.Column(db.Integer, nullable=False)
    create_on = db.Column(db.DateTime(), nullable=False, default=datetime.now(local_tz))
    user_token = db.Column(db.String(250), index=True, unique=True)
    session_token = db.Column(db.String(250), index=True)
    lock_status = db.Column(db.Boolean, default=True)  # True = Locked, False = Unlocked
    ref = db.Column(db.String(250))
    oauth_github = db.Column(db.String(100), nullable=True)
    pins = db.relationship('UserPin', backref='user', lazy=True)
    kyc_docs = db.relationship("UserKycDocs", backref="user", lazy=True)
    user_contact = db.relationship("UserContact", uselist=False, backref="user")
    # roles = db.relationship('Role', secondary=user_roles, backref=db.backref('users', lazy='dynamic'))
    # new_expanse = db.relationship("Expense", backref="user", lazy=True)
    # roles = db.relationship('Role', secondary=user_roles, backref='users')  # Kept backref only here
    roles = db.relationship('Role', secondary=user_roles, lazy='dynamic', overlaps="users")
    user_doctors = db.relationship("Doctors_profiles", back_populates='user', lazy=True)
    cashless = db.relationship("Cashless", backref="users", lazy=True)
    testimonials = db.relationship("Testimonial", backref="users", lazy=True)
    appointment = db.relationship("Appointment", back_populates="user", lazy=True)

    # new_phonebook = db.relationship("Phonebook", backref="user_phonebook", lazy=True)
    def is_super_admin(self):
        return self.access == ACCESS['super_admin']

    def is_admin(self):
        return self.access == ACCESS['admin']

    def allowed(self, access_level):
        return self.access >= access_level

    def unlock_app(self, pin):
        """Check if the PIN is correct to unlock the app."""
        active_pin = UserPin.query.filter_by(user_id=self.id, is_active=True).first()
        if active_pin and verify_pin(pin, active_pin.pin_hash):
            self.lock_status = False
            db.session.commit()
            return True
        return False

    def lock_app(self):
        """Lock the app and set the lock status to True."""
        self.lock_status = True
        db.session.commit()

    def __init__(self, **kwargs):
        for property, value in kwargs.items():
            if hasattr(value, '__iter__') and not isinstance(value, str):
                value = value[0]

            if property == 'password':
                value = hash_pass(value)  # Hash password
            elif property == 'pin':  # Assuming you have a field for the PIN
                value = hash_pin(value)  # Hash PIN

            setattr(self, property, value)

    def __repr__(self):
        return str(self.username)

    def has_permission(self, permission_name):
        """Check if the user has a specific permission"""
        for role in self.roles:
            for perm in role.permissions:
                if perm.name == permission_name:
                    return True
        return False


class Role(db.Model):
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    permissions = db.relationship('Permission', secondary=role_permissions, backref=db.backref('roles', lazy='dynamic'))
    # users = db.relationship('Users', secondary=user_roles, backref=db.backref('roles', lazy='dynamic'))
    # users = db.relationship('Users', secondary=user_roles, lazy='dynamic')  # Removed duplicate backref
    # permissions = db.relationship('Permission', secondary=role_permissions, lazy='dynamic')
    users = db.relationship('Users', secondary=user_roles, lazy='dynamic', overlaps="roles")

    def __repr__(self):
        return f"<Role {self.name}>"


class Permission(db.Model):
    __tablename__ = 'permissions'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    def __repr__(self):
        return f"<Permission {self.name}>"


class UserContact(db.Model):
    """Personal Details"""

    __tablename__ = "userContact"

    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), primary_key=True)  # one-to-one
    firstName = db.Column(db.String(50), nullable=False)
    middleName = db.Column(db.String(50))
    lastName = db.Column(db.String(50), nullable=False)
    dob = db.Column(db.Date, nullable=False)  # Date of Birth
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(50), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    pincode = db.Column(db.String(6), nullable=False)
    business_name = db.Column(db.String(250), nullable=False)
    profile = db.Column(db.String(250))
    cover_profile = db.Column(db.String(250))
    gender = db.Column(db.String(6), nullable=False)

    # Add c_markup and b_markup columns
    c_markup = db.Column(db.Float, nullable=False, default=0.5)  # Default markup for 'c'
    b_markup = db.Column(db.Float, nullable=False, default=0.5)  # Default markup for 'b'
    c_markup_payout = db.Column(db.Float, nullable=False, default=0.5)  # Default markup for 'c'
    b_markup_payout = db.Column(db.Float, nullable=False, default=0.5)  # Default markup for 'b'


class CallbackRequest(db.Model):
    __tablename__ = 'CallbackRequest'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    mobile = db.Column(db.String(15), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)  # Foreign key to Users


class UserKycDocs(db.Model):
    """KYC Documents associated with a user"""
    __tablename__ = "userKycDocs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)  # One-to-many relationship with Users
    kyc_name = db.Column(db.String(100), nullable=False)  # Name of the KYC document (e.g., PAN, Aadhar, etc.)
    kyc_value = db.Column(db.String(250),
                          nullable=False)  # Value of the KYC document (e.g., PAN number, Aadhar number, etc.)
    kyc_approval = db.Column(db.Boolean, default=False)  # True = Locked, False = Unlocked

    def __init__(self, user_id, kyc_name, kyc_value):
        self.user_id = user_id
        self.kyc_name = kyc_name
        self.kyc_value = kyc_value

    def __repr__(self):
        return f"<KYC {self.kyc_name}: {self.kyc_value}>"


class UserPin(db.Model):
    """Pin model to store hashed user pins and their status."""
    __tablename__ = 'user_pin'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)  # Foreign key to Users
    pin_hash = db.Column(db.LargeBinary)
    is_active = db.Column(db.Boolean, default=False)  # Only one active pin at a time
    created_on = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def __init__(self, user_id, pin, is_active=False):
        self.user_id = user_id
        self.pin_hash = hash_pin(pin)  # Hash the pin
        self.is_active = is_active  # Can now be set explicitly

    def __repr__(self):
        return f"<UserPin {self.id} for User {self.user_id}>"


class OAuth(OAuthConsumerMixin, db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey("Users.id", ondelete="cascade"), nullable=False)
    user = db.relationship(Users)


# Admin data tables start form here
# doctors table
class Doctors_profiles(db.Model):
    __tablename__ = 'doctors_profiles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text, nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    degree = db.Column(db.Text, nullable=False)
    speciality = db.Column(db.Text, nullable=False)
    experience = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)

    # Foreign key to Department table
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=True)
    token = db.Column(db.String(64), unique=True, nullable=False, default=lambda: secrets.token_hex(16))
    testimonials = db.relationship('Testimonial', back_populates='doctor', cascade="all, delete")

    # Relationships
    user = db.relationship('Users', back_populates='user_doctors')
    department = db.relationship('Department', back_populates='doctors')  # ✅ Add this
    appointment = db.relationship("Appointment", back_populates="doctors", lazy=True)
    image = db.relationship('DoctorImage', back_populates='doctor', uselist=False, cascade="all, delete")
    meta_info = db.relationship('DoctorMetadata', back_populates='doctor', uselist=False, cascade="all, delete")


class DoctorMetadata(db.Model):
    __tablename__ = 'doctor_metadata'

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_profiles.id'), nullable=False)
    main_title = db.Column(db.Text, nullable=True)
    meta_description = db.Column(db.Text, nullable=True)
    meta_keywords = db.Column(db.Text, nullable=True)
    og_title = db.Column(db.Text, nullable=True)
    og_description = db.Column(db.Text, nullable=True)
    og_image = db.Column(db.Text, nullable=True)
    twitter_title = db.Column(db.Text, nullable=True)
    twitter_description = db.Column(db.Text, nullable=True)
    canonical_url = db.Column(db.Text, nullable=True)

    doctor = db.relationship('Doctors_profiles', back_populates='meta_info')


class DoctorImage(db.Model):
    __tablename__ = 'doctor_image'

    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_profiles.id'), unique=True, nullable=False,
                          primary_key=True)
    image_url = db.Column(db.String(255), nullable=False)

    # One-to-one relationship with Doctors_profiles
    doctor = db.relationship('Doctors_profiles', back_populates='image')


# Department table
class Department(db.Model):
    __tablename__ = 'department'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    token = db.Column(db.String(64), unique=True, nullable=False, default=lambda: secrets.token_hex(16))

    # Relationship with doctors
    doctors = db.relationship('Doctors_profiles', back_populates='department', lazy=True)

    # ✅ Add this relationship to fix the error
    appointments = db.relationship("Appointment", back_populates="department")  # Fixed ✅

    image = db.relationship('DepartmentImage', back_populates='department', uselist=False, cascade="all, delete")


class DepartmentImage(db.Model):
    __tablename__ = 'department_image'

    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), unique=True, nullable=False, primary_key=True)
    image_url = db.Column(db.String(255), nullable=False)

    # One-to-one relationship with department
    department = db.relationship('Department', back_populates='image')


# Cashless table
class Cashless(db.Model):
    __tablename__ = 'cashless'

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(128), unique=True, nullable=False)
    links = db.Column(db.String(256), nullable=False)  # Removed unique=True
    description = db.Column(db.String(512), nullable=False)  # Fixed typo and increased length
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)  # Foreign key to Users

    # Relationship
    image = db.relationship('CashlessImage', back_populates='cashless_relation', uselist=False, cascade="all, delete")


class CashlessImage(db.Model):
    __tablename__ = 'cashless_image'

    cashless_id = db.Column(db.Integer, db.ForeignKey('cashless.id'), unique=True, nullable=False, primary_key=True)
    image_url = db.Column(db.String(255), nullable=False)

    # One-to-one relationship with Doctors_profiles
    cashless_relation = db.relationship('Cashless', back_populates='image')


# Testimonial table
class Testimonial(db.Model):
    __tablename__ = 'testimonials'

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_profiles.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=True)
    patient_name = db.Column(db.String(200), nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 rating system
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    doctor = db.relationship('Doctors_profiles', back_populates='testimonials')
    user = db.relationship('Users', back_populates='testimonials', foreign_keys=[user_id])
    image = db.relationship('TestimonialImage', back_populates='testimonial', uselist=False, cascade="all, delete")


class TestimonialImage(db.Model):
    __tablename__ = 'testimonial_image'

    testimonial_id = db.Column(db.Integer, db.ForeignKey('testimonials.id'), unique=True, nullable=False,
                               primary_key=True)
    image_url = db.Column(db.String(255), nullable=False)

    # One-to-one relationship with Doctors_profiles
    testimonial = db.relationship('Testimonial', back_populates='image')


class Appointment(db.Model):
    __tablename__ = 'appointment'

    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_profiles.id'), nullable=False)
    visited_before = db.Column(db.Boolean, nullable=False, default=False)
    date = db.Column(db.DateTime, nullable=False)
    patient_name = db.Column(db.String(128), nullable=False)
    patient_email = db.Column(db.String(128), nullable=False)
    patient_phone = db.Column(db.String(20), nullable=False)
    message = db.Column(db.String(512), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)

    # ✅ Match the name to `appointments` in Department
    department = db.relationship('Department', back_populates="appointments")  # Fixed ✅
    doctors = db.relationship('Doctors_profiles', back_populates="appointment", lazy=True)
    user = db.relationship('Users', back_populates='appointment')


class Blog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    banner_image = db.Column(db.String(200), nullable=False)
    content1 = db.Column(db.Text, nullable=False)
    normal_image1 = db.Column(db.String(200), nullable=False)
    content2 = db.Column(db.Text, nullable=True)
    normal_image2 = db.Column(db.String(200), nullable=True)
    content3 = db.Column(db.String(200), nullable=True)
    normal_image3 = db.Column(db.String(200), nullable=True)
    content4 = db.Column(db.String(200), nullable=True)
    slug = db.Column(db.String(200), unique=True, nullable=False)  # New column

    # Automatically generate a slug when a new blog is created
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.slug = slugify(self.title)


@login_manager.user_loader
def user_loader(id):
    return Users.query.filter_by(id=id).first()


@login_manager.request_loader
def request_loader(request):
    username = request.form.get('username')
    user = Users.query.filter_by(username=username).first()
    return user if user else None
