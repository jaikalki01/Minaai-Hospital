# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
import random
from functools import wraps

from flask import Flask, render_template, redirect, request, session, url_for, flash, jsonify
from flask_login import login_user, current_user, login_required
from apps import db
from apps.home import blueprint
from apps.home.forms import *
from apps.common.models import CallbackRequest, Role, Permission
from flask import render_template, request
from flask_login import login_required, current_user
from jinja2 import TemplateNotFound
from flask_cors import cross_origin

domain_directory_map = {
    "jaikalki.in": "jaikalki_web",
    "jaikalki.com": "jaikalki_web",
    "www.jaikalki.in": "jaikalki_web",
    "www.jaikalki.com": "jaikalki_web",
    "gravitydigi.in": "home",
    "gravitydigi.com": "home",
    "www.gravitydigi.in": "home",
    "www.gravitydigi.com": "home",
    "localhost": "jaikalki_web",  # Localhost support
    "127.0.0.1": "jaikalki_web",
    "lucknow.jaikalki.com": "jaikalki_lucknow",  # Localhost support

    # Localhost IP
}



# Call this function after creating tables


@blueprint.route('/')
def route_default():
    try:
        # Map domains (including localhost) to directories


        # Get the current host and map to the appropriate directory
        current_host = request.host.split(':')[0]  # Remove port if present
        base_directory = domain_directory_map.get(current_host, "home")  # Default to "home" if not matched

        # Construct the path for the default index template
        default_template = f"{base_directory}/index.html"

        # Debug log (optional)
        # print(f"Rendering default template: {default_template} for host: {current_host}")

        form = CallbackForm()
        return render_template(default_template, segment='index', form=form)

    except TemplateNotFound:
        # Debug log (optional)
        # print(f"Template not found for default route")
        return render_template('home/404.html'), 404
    except Exception as e:
        # Debug log (optional)
        # print(f"Error occurred: {e}")
        return render_template('home/404.html'), 500


@blueprint.route('/sitemap.xml')
def site_map():
    return render_template('jaikalki_web/sitemap.xml')



ALLOWED_ORIGINS = [
    "https://jaikalki.com",
    "https://jaikalki.in",
    "https://gravitydigi.in",
    "https://gravitydigi.com",
    "https://www.jaikalki.in",
    "https://www.jaikalki.com",
    "https://www.gravitydigi.in",
    "https://www.gravitydigi.com",
    "localhost",
    "http://127.0.0.1:5000/",
    "https://lucknow.jaikalki.com"
]

def validate_origin(f):
    """Decorator to validate the request's Origin header."""
    @wraps(f)
    def wrapped_function(*args, **kwargs):
        origin = request.headers.get('Origin')
        if origin not in ALLOWED_ORIGINS:
            return jsonify({"error": "Access denied. Invalid domain."}), 403
        return f(*args, **kwargs)
    return wrapped_function



# Register the filter with Jinja
#blueprint.jinja_env.filters['math_problem'] = generate_math_problem

"""@blueprint.route('/api/submit', methods=['POST'])
#@cross_origin(origins=ALLOWED_ORIGINS)
#@validate_origin  # Add the origin validation decorator
def submit_form():
    data = request.json
    print("Request data:", request.data)
    print("Parsed JSON:", request.json)

    if not data:
        return jsonify({"error": "Invalid data"}), 400
    print("Request data:", request.data)
    print("Parsed JSON:", request.json)

    try:
        name = data.get('name')
        email = data.get('email')
        mobile = data.get('mobile')
        subject = data.get('subject')
        message = data.get('message')
        math_answer = data.get('math_answer')  # User's answer
        correct_answer = data.get('correct_answer')  # Server's correct answer

        # Validate fields
        if not all([name, email, subject,mobile, message, math_answer, correct_answer]):
            return jsonify({"error": "All fields are required"}), 400

        # Validate the math problem
        if int(math_answer) != int(correct_answer):
            return jsonify({"error": "Incorrect math answer. Please try again."}), 400

        # Save the form data to the database
        callback_request = CallbackRequest(
            name=name,
            email=email,
            mobile=mobile,
            subject=subject,
            message=message,
        )
        db.session.add(callback_request)
        db.session.commit()
        print("Request data:", request.data)
        print("Parsed JSON:", request.json)

        return jsonify({"success": "Your request has been submitted successfully!"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500"""

@blueprint.route('/api/submit', methods=['POST'])
@cross_origin(origins=ALLOWED_ORIGINS)
@validate_origin
def submit_form():
    data = request.json
    if not data:
        return jsonify({"error": "Invalid data"}), 400

    try:
        name = data.get('name')
        email = data.get('email')
        mobile = data.get('mobile')
        subject = data.get('subject')
        message = data.get('message')
        math_answer = data.get('math_answer')  # User's answer
        correct_answer = data.get('correct_answer')  # Server's correct answer

        # Validate fields
        if not all([name, email, mobile, subject, message, math_answer, correct_answer]):
            return jsonify({"error": "All fields are required"}), 400

        # Validate the math problem
        if int(math_answer) != int(correct_answer):
            return jsonify({"error": "Incorrect math answer. Please try again."}), 400

        # Save the form data to the database
        callback_request = CallbackRequest(
            name=name,
            email=email,
            mobile=mobile,
            subject=subject,
            message=message,
        )
        db.session.add(callback_request)
        db.session.commit()

        return jsonify({"message": "Your request has been submitted successfully!"}), 200
    except Exception as e:
        print("Error occurred:", str(e))  # Print full error for debugging
        return jsonify({"error": str(e)}), 500




@blueprint.route('/<path:template>')  # Use <path:template> for subdirectory support
def route_template(template):
    try:
        # Map domains (including localhost) to directories


        # Get the current host and map to the appropriate directory
        current_host = request.host.split(':')[0]  # Remove port if present
        base_directory = domain_directory_map.get(current_host, "home")  # Default to "home" if not matched

        # Ensure the template ends with '.html'
        if not template.endswith('.html'):
            template += '.html'

        # Construct the full path
        full_path = f"{base_directory}/{template}"

        # Debug log (optional)
        # print(f"Attempting to render template: {full_path} for host: {current_host}")

        segment = get_segment(request)
        form = CallbackForm()
        return render_template(full_path, segment=segment, form=form)

    except TemplateNotFound:
        # Debug log (optional)
        # print(f"Template not found: {template}")
        return render_template('jaikalki_web/404.html'), 404
    except Exception as e:
        # Debug log (optional)
        # print(f"Error occurred: {e}")
        return render_template('jaikalki_web/404.html'), 500


# Helper - Extract current page name from request
def get_segment(request):
    try:
        segment = request.path.split('/')[-1]
        if segment == '':
            segment = 'index'
        return segment
    except:
        return None

