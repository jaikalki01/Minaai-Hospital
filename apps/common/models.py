# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
from enum import unique

from flask_login import UserMixin

from sqlalchemy.orm import relationship
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin

from apps import db, login_manager
from sqlalchemy import text
from apps.common.util import hash_pass, hash_pin, verify_pin
from pytz import timezone
from datetime import datetime

local_tz = timezone('Asia/Kolkata')  # replace with your local timezone
time_now = datetime.now(local_tz)
get_time_now = time_now.strftime('%Y-%m-%d %H:%M:%S %Z%z')
ACCESS = {

    'super_admin': 1,

    'b2b': 2,
    'merchant': 3,
    'employee': 4,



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

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(64), unique=True)
    email         = db.Column(db.String(64), unique=True)
    password      = db.Column(db.LargeBinary)
    mobile = db.Column(db.String(10), nullable=False)
    access = db.Column(db.Integer, nullable=False)
    create_on = db.Column(db.DateTime(), nullable=False, default=datetime.now(local_tz))
    user_token = db.Column(db.String(250), index=True, unique=True)
    session_token = db.Column(db.String(250), index=True)
    lock_status = db.Column(db.Boolean, default=True)  # True = Locked, False = Unlocked
    ref = db.Column(db.String(250))
    oauth_github  = db.Column(db.String(100), nullable=True)
    pins = db.relationship('UserPin', backref='user', lazy=True)
    kyc_docs = db.relationship("UserKycDocs", backref="user", lazy=True)
    user_contact = db.relationship("UserContact", uselist=False, backref="user")
    #roles = db.relationship('Role', secondary=user_roles, backref=db.backref('users', lazy='dynamic'))
    #new_expanse = db.relationship("Expense", backref="user", lazy=True)
    #roles = db.relationship('Role', secondary=user_roles, backref='users')  # Kept backref only here
    roles = db.relationship('Role', secondary=user_roles, lazy='dynamic', overlaps="users")

# doctors table
class Doctorstable(db.Model, UserMixin):
    __tablename__ = 'doctorstable'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(64), unique=True, nullable=False)
    degree = db.Column(db.String(64), nullable=False)
    speciality = db.Column(db.String(64), nullable=False)
    experience = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(256), nullable=True)
    user_id = db.Column(db.Integer, unique=True, nullable=False)

# department table
class Department(db.Model, UserMixin):
    __tablename__ = 'department'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(256), nullable=True)

    # Foreign key relationship with doctors table
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctorstable.id'), nullable=True)

    # Define relationship
    doctor = db.relationship('Doctorstable', backref='department', lazy=True)

# Cashless table
class Cashless(db.Model, UserMixin):
    __tablename__ = 'cashless'

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(128), unique=True, nullable=False)
    links = db.Column(db.String(256), nullable=False)  # Removed unique=True
    image = db.Column(db.String(256), nullable=False)  # Increased length for image URLs
    description = db.Column(db.String(512), nullable=False)  # Fixed typo and increased length

# Testimonial table
class Testimonial(db.Model, UserMixin):  # Fixed class name
    __tablename__ = 'testimonial'  # Fixed table name

    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(128), unique=True, nullable=False)  # Fixed spelling
    review = db.Column(db.String(512), nullable=False)  # Increased length for detailed reviews
    image = db.Column(db.String(256), nullable=False)  # Increased length for image URLs
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # Foreign key

# Appointment table
class Appointment(db.Model, UserMixin):
    __tablename__ = 'appointment'

    id = db.Column(db.Integer, primary_key=True)  # Added unique ID
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)  # Foreign key for department
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctorstable.id'), nullable=False)  # Foreign key for doctor
    visited_before = db.Column(db.Boolean, nullable=False, default=False)  # Boolean value
    date = db.Column(db.DateTime, nullable=False)  # DateTime for appointment date
    patient_name = db.Column(db.String(128), nullable=False)  # Fixed spelling & changed type
    patient_email = db.Column(db.String(128), nullable=False)  # Fixed spelling & removed unique=True
    patient_phone = db.Column(db.String(20), nullable=False)  # Phone numbers don't need to be unique
    message = db.Column(db.String(512), nullable=True)  # Increased length & removed unique=True
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Foreign key for user

    # Relationships
    department = db.relationship('Department', backref='appointments', lazy=True)
    doctor = db.relationship('Doctorstable', backref='appointments', lazy=True)
    user = db.relationship('User', backref='appointments', lazy=True)

    # Relationship to User (Assuming there's a Users table)
    user = db.relationship('User', backref='testimonials', lazy=True)

    def is_super_admin(self):
            return self.access == ACCESS['super_admin']

    def is_b2b(self):
        return self.access == ACCESS['b2b']
    def is_merchant(self):
        return self.access == ACCESS['merchant']

    def is_employee(self):
        return self.access == ACCESS['employee']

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

    def get_associated_merchants(self):
        if self.is_b2b():
            current_user_token = self.user_token
            return Users.query.filter(Users.ref.contains(current_user_token)).limit(7).all()
        return []




    def get_merchants_count(self):
        if self.is_b2b():
            current_user_token = self.user_token
            return Users.query.filter(Users.ref.contains(current_user_token)).count()
        return []



    def get_associated_merchants_all(self):
        if self.is_b2b():
            current_user_token = self.user_token
            return Users.query.filter(Users.ref.contains(current_user_token)).all()
        return []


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
    #users = db.relationship('Users', secondary=user_roles, backref=db.backref('roles', lazy='dynamic'))
    #users = db.relationship('Users', secondary=user_roles, lazy='dynamic')  # Removed duplicate backref
    #permissions = db.relationship('Permission', secondary=role_permissions, lazy='dynamic')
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


"""
class B2BMerchantMapping(db.Model):
    __tablename__ = 'b2b_merchant_mapping'

    id = db.Column(db.Integer, primary_key=True)
    b2b_user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)
    merchant_user_id = db.Column(db.Integer, db.ForeignKey('Users.id'), nullable=False)

    b2b_user = db.relationship("Users", foreign_keys=[b2b_user_id], backref="mapped_merchants")
    merchant_user = db.relationship("Users", foreign_keys=[merchant_user_id], backref="b2b_mapped_to")

    def __repr__(self):
        return f"B2B User {self.b2b_user.username} -> Merchant {self.merchant_user.username}"""


@login_manager.user_loader
def user_loader(id):
    return Users.query.filter_by(id=id).first()


@login_manager.request_loader
def request_loader(request):
    username = request.form.get('username')
    user = Users.query.filter_by(username=username).first()
    return user if user else None

