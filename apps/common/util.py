# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

import os
import hashlib
import binascii
import random
from functools import wraps

from flask import flash, redirect, url_for, jsonify
from flask_login import current_user

#from apps.admin.forms import *
from apps.common.models import *
from apps import db

# Inspiration -> https://www.vitoshacademy.com/hashing-passwords-in-python/

def permission_required(permission):
    """Decorator to check if user has a specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.has_permission(permission):
                flash("You do not have permission to access this page.", "danger")
                return redirect(url_for('admin_blueprint.dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def hash_pass(password):
    """Hash a password for storing."""

    salt = hashlib.sha256(os.urandom(60)).hexdigest().encode('ascii')
    pwdhash = hashlib.pbkdf2_hmac('sha512', password.encode('utf-8'),
                                  salt, 100000)
    pwdhash = binascii.hexlify(pwdhash)
    return (salt + pwdhash)  # return bytes

def hash_pin(pin):
    """Hash a password for storing."""

    salt = hashlib.sha256(os.urandom(60)).hexdigest().encode('ascii')
    pwdhash = hashlib.pbkdf2_hmac('sha512', pin.encode('utf-8'),
                                  salt, 100000)
    pwdhash = binascii.hexlify(pwdhash)
    return (salt + pwdhash)  # return bytes


def verify_pass(provided_password, stored_password):
    """Verify a stored password against one provided by user"""

    stored_password = stored_password.decode('ascii')
    salt = stored_password[:64]
    stored_password = stored_password[64:]
    pwdhash = hashlib.pbkdf2_hmac('sha512',
                                  provided_password.encode('utf-8'),
                                  salt.encode('ascii'),
                                  100000)
    pwdhash = binascii.hexlify(pwdhash).decode('ascii')
    return pwdhash == stored_password


def verify_pin(provided_pin, stored_pin):
    """Verify a stored password against one provided by user"""

    stored_password = stored_pin.decode('ascii')
    salt = stored_password[:64]
    stored_password = stored_password[64:]
    pwdhash = hashlib.pbkdf2_hmac('sha512',
                                  provided_pin.encode('utf-8'),
                                  salt.encode('ascii'),
                                  100000)
    pwdhash = binascii.hexlify(pwdhash).decode('ascii')
    return pwdhash == stored_password


def get_total_users_by_access(access_level):
    """Fetch total users based on access level."""
    return Users.query.filter_by(access=access_level).count()

def get_users_list_by_access(access_level, limit=7):
    """Fetch a list of users based on access level."""
    return Users.query.filter_by(access=access_level).order_by(Users.id.desc()).limit(limit).all()


def generate_math_problem(_):
    num1 = random.randint(1, 10)
    num2 = random.randint(1, 10)
    correct_answer = num1 + num2
    return {"num1": num1, "num2": num2, "correct_answer": correct_answer}


import logging


# Configure Logging
logging.basicConfig(level=logging.DEBUG)

# Functions to fetch data with debugging
async def get_doctors():
    """Fetch all doctors asynchronously and return as a list of dictionaries."""
    doctors = await db.session.execute(db.select(Doctors_profiles))
    doctors_list = [{"id": doctor.id, "name": doctor.name} for doctor in doctors.scalars()]

    print("Doctors List:", doctors_list)  # Debugging print
    return doctors_list

def get_departments():
    """Fetch all departments and return as a list of dictionaries."""
    departments = Department.query.all()
    department_list = [{"id": dept.id, "category": dept.category} for dept in departments]
    print("Fetched Departments:", department_list)  # Debug print
    logging.debug(f"Fetched Departments: {department_list}")  # Logging for more persistent tracking
    return department_list

# Registering the filters


