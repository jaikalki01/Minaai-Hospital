# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
import os
import random

from flask import Flask, render_template, redirect, request, session, url_for, flash,current_app
from flask_login import login_user, current_user, login_required
from werkzeug.utils import secure_filename

from flask import request
from flask_paginate import Pagination, get_page_args

from flask_paginate import Pagination, get_page_parameter

from apps import db
from apps.admin import blueprint
from flask import render_template, request
from flask_login import login_required, current_user
from jinja2 import TemplateNotFound
from apps.common.util import verify_pass, verify_pin, permission_required
from apps.admin.forms import *
from apps.common.models import *  # Assuming your model is named `UserPin`
#from apps.authentication.util import verify_pin
from apps.admin.controller import *
from apps import config
from flask import jsonify
import subprocess


@blueprint.route('/validate_username', methods=['GET'])
@login_required
def validate_username():
    username = request.args.get('username')
    if Users.query.filter_by(username=username).first():
        return jsonify(message='Username is already taken.', available=False)
    return jsonify(message='Username is available.', available=True)

@blueprint.route('/validate_email', methods=['GET'])
@login_required
def validate_email():
    email = request.args.get('email')
    if Users.query.filter_by(email=email).first():
        return jsonify(message='Email is already registered.', available=False)
    return jsonify(message='Email is available.', available=True)




@blueprint.route('/admin/unlock', methods=['GET', 'POST'])
@login_required
def unlock():
    if not current_user.lock_status:
        return redirect(url_for('admin_blueprint.dashboard'))

    if request.method == 'POST':
        pin = request.form.get('pin')
        password = request.form.get('password')
        #print(f'password:{password}, pin:{pin}')
        if pin:
            if current_user.unlock_app(pin):
                flash('Unlocked successfully!', 'success')
                return redirect(url_for('admin_blueprint.dashboard'))  # Redirect to index after unlocking
            flash('Incorrect PIN. Please try again.', 'danger')

        if password:
            if verify_pass(password, current_user.password):
                #print(f'password:{password}', verify_pass(password, current_user.password))
                current_user.lock_status = False
                db.session.commit()  # Save the change to the database
                flash('Unlocked successfully using password!', 'success')
                return redirect(url_for('admin_blueprint.dashboard'))  # Redirect after unlocking
            flash('Incorrect password. Please try again.', 'danger')

    return render_template('admin/dashboard/page-lock.html')



@blueprint.route('/admin/lock', methods=['GET', 'POST'])
@login_required
def lock():
    current_user.lock_status = True
    db.session.commit()  # Save the change to the database
    return redirect(url_for('admin_blueprint.unlock'))  # Redirect to the unlock page





@blueprint.route('/admin/set_pin', methods=['GET', 'POST'])
@login_required
def set_pin():
    form = PinForm()

    if request.method == 'POST':  # Explicit check for POST method
        pin = request.form.get('pin')  # Get the PIN from the hidden input field
        if pin and not form.pin.errors:
            user_id = current_user.id

            # Proceed with the logic for checking existing pins and storing the new pin
            existing_pins = UserPin.query.filter_by(user_id=user_id).order_by(UserPin.id).all()

            # Check if new pin is the same as any of the previous pins
            for stored_pin_obj in existing_pins:
                if verify_pin(pin, stored_pin_obj.pin_hash):
                    flash('New pin cannot be the same as any of your previous pins. Please choose a different pin.', 'danger')
                    return render_template('admin/dashboard/pin_generate.html', form=form)

            # Deactivate old pins
            for stored_pin_obj in existing_pins:
                stored_pin_obj.is_active = False

            # Save new pin
            new_pin = UserPin(user_id=user_id, pin=pin, is_active=True)
            db.session.add(new_pin)

            # Commit new pin to the database
            db.session.commit()

            # After committing the new pin, ensure that only 5 pins are kept
            existing_pins = UserPin.query.filter_by(user_id=user_id).order_by(UserPin.id).all()

            # If there are more than 5 pins, delete the oldest ones
            if len(existing_pins) > 5:
                # Calculate how many pins need to be deleted
                pins_to_delete = len(existing_pins) - 5

                # Delete the extra pins (the oldest ones)
                for old_pin in existing_pins[:pins_to_delete]:
                    db.session.delete(old_pin)

                # Commit the changes after deleting
                db.session.commit()

            flash('Pin set successfully!', 'success')
            return redirect(url_for('admin_blueprint.set_pin'))

    return render_template('admin/dashboard/pin_generate.html', form=form)








@blueprint.route('/admin/query', methods=['GET', 'POST'])
@login_required
@permission_required("query_access")
def query():

    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked

    if current_user.is_super_admin():
        # Get search query from the request arguments
        search_query = request.args.get('search', '')

        # Construct search query using filter with LIKE
        if search_query:
            users = CallbackRequest.query.filter(
                (CallbackRequest.email.ilike(f"%{search_query}%")) |
                (CallbackRequest.mobile.ilike(f"%{search_query}%"))
            ).paginate(per_page=10, page=request.args.get('page', 1, type=int))
        else:
            # Fetch users without a search filter
            users = CallbackRequest.query.paginate(per_page=10, page=request.args.get('page', 1, type=int))

        # Handle delete action if present
        if request.method == 'POST':
            delete_id = request.form.get('delete_id')
            if delete_id:
                callback_request = CallbackRequest.query.get(delete_id)
                if callback_request:
                    db.session.delete(callback_request)
                    db.session.commit()
                    flash('Callback request has been deleted successfully.', 'success')
                else:
                    flash('Callback request not found.', 'danger')
            return redirect(url_for('admin_blueprint.query'))

        return render_template('admin/dashboard/query.html', users=users, search_query=search_query)
    if current_user.is_b2b():
        return redirect(url_for('admin_blueprint.b2b_dashboard'))

    else:
        return render_template('admin/page-403.html'), 403





@blueprint.route('/admin/dashboard')
@login_required
def dashboard():
    total_doctors = Doctors_profiles.query.count()
    total_departments = Department.query.count()
    total_testimonials = Testimonial.query.count()
    total_cashless_providers = Cashless.query.count()
    total_appointments = Appointment.query.count()

    return render_template('admin/admin/minaai-dashboard.html',
                           total_doctors=total_doctors,
                           total_departments=total_departments,
                           total_testimonials=total_testimonials,
                           total_cashless_providers=total_cashless_providers,
                           total_appointments=total_appointments)
    return render_template('admin/admin/minaai-dashboard.html', segment='index',)



@blueprint.route('admin/register', methods=['GET', 'POST'])
@login_required
@permission_required("register_user")
def register_user():
    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked

    if current_user.is_super_admin():
        form = RegistrationForm()

        if form.validate_on_submit():
            # Create a new user
            new_user = Users(
                username=form.username.data,
                email=form.email.data,
                mobile=form.mobile.data,
                password=form.password.data,
                access=form.access.data,
                user_token=str(uuid.uuid4()), # Generate UUID for user token
                ref = form.b2b_user.data
            )

            db.session.add(new_user)
            db.session.commit()

            flash(f'User {new_user.username} registered successfully!', 'success')
            return redirect(url_for('admin_blueprint.register_user'))
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        users = Users.query.paginate(page=page, per_page=per_page)
        return render_template('admin/dashboard/create_user.html', form=form, users=users)
    if current_user.is_b2b():
        return redirect(url_for('admin_blueprint.b2b_dashboard'))

    else:
        return render_template('admin/page-403.html'), 403

@blueprint.route('admin/edit_user/<user_token>', methods=['GET', 'POST'])
@login_required
@permission_required("register_user_edit")
def edit_user(user_token):
    if current_user.lock_status:
        return redirect(url_for('admin_blueprint.unlock'))

    if current_user.is_super_admin():
        user = Users.query.filter_by(user_token=user_token).first_or_404()

        # Instantiate the forms
        password_form = PasswordForm()
        #b2b_form = B2BUserForm(obj=user)
        details_form = UserDetailsForm(obj=user)  # Pre-populate with user data

        # Handle Password Form Submission
        if password_form.submit.data and password_form.validate_on_submit():
            if password_form.password.data:
                user.password = hash_pass(password_form.password.data)
                db.session.commit()
                flash('Password updated successfully!', 'success')
            else:
                flash('Please enter a new password.', 'danger')

        # Handle B2B User Form Submission

        # Handle User Details Form Submission
        if details_form.submit.data and details_form.validate_on_submit():
            details_form.populate_obj(user)
            db.session.commit()
            flash(f'User {user.username} updated successfully!', 'success')

        # Render the forms
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        users = Users.query.paginate(page=page, per_page=per_page)
        return render_template('admin/dashboard/edit_user.html', user=user, users=users,
                               password_form=password_form,
                               #b2b_form=b2b_form,
                               details_form=details_form)

    if current_user.is_b2b():
        return redirect(url_for('admin_blueprint.b2b_dashboard'))
    else:
        return render_template('admin/page-403.html'), 403

        # Render the forms


@blueprint.route('admin/member_list', methods=['GET', 'POST'])
@login_required
@permission_required("member_list_view")
def member_list():
    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked

    if current_user.is_super_admin():
        page = request.args.get('page', 1, type=int)
        #limit = request.args.get('limit', 10, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search_query = request.args.get('search', '')
        query = Users.query.filter(
            (Users.username.ilike(f'%{search_query}%')) |
            (Users.mobile.ilike(f'%{search_query}%')) |
            (Users.email.ilike(f'%{search_query}%'))
        ).order_by(Users.id.desc())  # Order by transaction date

        # Correct pagination call
        users = query.paginate(page=page, per_page=per_page)

        #page = request.args.get('page', 1, type=int)

        #users = Users.query.paginate(page=page, per_page=per_page)
        return render_template('admin/dashboard/member_list.html',  users=users)

    if current_user.is_b2b():
        return redirect(url_for('admin_blueprint.b2b_dashboard'))

    else:
        return render_template('admin/page-403.html'), 403


@blueprint.route('/user/<user_token>/add_details', methods=['GET', 'POST'])
@login_required
@permission_required("register_user")
def add_details(user_token):
    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked

    if current_user.is_super_admin():
    # Fetch the user using the user_id
        user = Users.query.filter_by(user_token=user_token).first()

        # Check if the user already has a contact record, else create a blank one
        user_contact = UserContact.query.filter_by(user_id=user.id).first()

        form = UserContactForm()

        # If form is submitted and validated, update or add details
        if form.validate_on_submit():
            if user_contact:
                # Update the existing details
                user_contact.firstName = form.firstName.data
                user_contact.middleName = form.middleName.data
                user_contact.lastName = form.lastName.data
                user_contact.dob = form.dob.data
                user_contact.address = form.address.data
                user_contact.city = form.city.data
                user_contact.state = form.state.data
                user_contact.pincode = form.pincode.data
                user_contact.business_name = form.business_name.data
                user_contact.c_markup = 0
                user_contact.b_markup = 0
                user_contact.c_markup_payout = 0
                user_contact.b_markup_payout = 0
                user_contact.gender = form.gender.data
            else:
                # Create new contact details
                user_contact = UserContact(
                    user_id=user.id,
                    firstName=form.firstName.data,
                    middleName=form.middleName.data,
                    lastName=form.lastName.data,
                    dob=form.dob.data,
                    address=form.address.data,
                    city=form.city.data,
                    state=form.state.data,
                    pincode=form.pincode.data,
                    business_name=form.business_name.data,
                    c_markup =0,
                    b_markup = 0,
                    c_markup_payout=0,
                    b_markup_payout=0,
                    gender = form.gender.data
                )
                db.session.add(user_contact)

            db.session.commit()
            flash('Details updated successfully!', 'success')
            return redirect(url_for('admin_blueprint.add_details', user_token=user_token))  # Redirect to profile or another route

        # Populate form with existing details if they exist
        if user_contact:
            form.firstName.data = user_contact.firstName
            form.middleName.data = user_contact.middleName
            form.lastName.data = user_contact.lastName
            form.dob.data = user_contact.dob
            form.address.data = user_contact.address
            form.city.data = user_contact.city
            form.state.data = user_contact.state
            form.pincode.data = user_contact.pincode
            form.business_name.data = user_contact.business_name
            form.gender.data = user_contact.gender

        return render_template('admin/dashboard/add_details.html', form=form, user=user)
    if current_user.is_b2b():
        return redirect(url_for('admin_blueprint.b2b_dashboard'))

    else:
        return render_template('admin/page-403.html'), 403


@blueprint.route('/user/<user_token>/add_kyc')
@login_required
@permission_required("register_user")
def add_kyc(user_token):
    # Logic for adding KYC
    pass


@blueprint.route('/user/<user_token>/view_profile')
@login_required
@permission_required("view_profile")
def view_profile(user_token):
    user = Users.query.filter_by(user_token=user_token).first()
    contact = UserContact.query.filter_by(user_id=user.id).first()
    kyc_docs = UserKycDocs.query.filter_by(user_id=user.id).all()

    return render_template('admin/dashboard/view_profile.html',user_id=user.id, user=user,user_token=user_token, contact=contact, kyc_docs=kyc_docs)


@blueprint.route('/user/<user_token>/view_profile_for_all')
@login_required
@permission_required("view_profile")
def view_profile_for_all(user_token):
    user = Users.query.filter_by(user_token=user_token).first()
    contact = UserContact.query.filter_by(user_id=user.id).first()
    kyc_docs = UserKycDocs.query.filter_by(user_id=user.id).all()

    return render_template('admin/dashboard/other_view_profile.html',user_id=user.id, user=user,user_token=user_token, contact=contact, kyc_docs=kyc_docs)

@blueprint.route('/user/<user_token>/upload_cover_photo', methods=['POST'])
@login_required
@permission_required("register_user")
def upload_cover_photo(user_token):
    users = Users.query.filter_by(user_token=user_token).first()
    if not users:
        #print("User not found.")
        return jsonify(success=False, message='User not found.'), 404

    user_id = users.id
    user = UserContact.query.get_or_404(user_id)
    cover_photo = request.files.get('cover_photo')

    if cover_photo:
        if user.cover_profile and os.path.exists(user.cover_profile):
            os.remove(user.cover_profile)

        filename = f"{uuid.uuid4()}.jpg"
        save_path = os.path.join('apps', 'static', 'assets', 'img', 'team', filename)

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        cover_photo.save(save_path)
        user.cover_profile = filename
        db.session.commit()

        #print(f"Cover photo uploaded successfully: {save_path}")
        return jsonify(success=True, message='Cover photo uploaded successfully!', image_url=f"/static/assets/img/team/{filename}")
    else:
        #print("Failed to upload cover photo.")
        return jsonify(success=False, message='Failed to upload cover photo.'), 400


@blueprint.route('/user/<user_token>/upload_profile_photo', methods=['POST'])
@login_required
@permission_required("register_user")
def upload_profile_photo(user_token):
    users = Users.query.filter_by(user_token=user_token).first()
    if not users:
        #print("User not found.")
        return jsonify(success=False, message='User not found.'), 404

    user_id = users.id
    user = UserContact.query.get_or_404(user_id)
    profile_photo = request.files.get('profile_photo')

    if profile_photo:
        if user.profile and os.path.exists(user.profile):
            os.remove(user.profile)

        filename = f"{uuid.uuid4()}.jpg"
        save_path = os.path.join('apps', 'static', 'assets', 'img', 'team', filename)

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        profile_photo.save(save_path)
        user.profile = filename
        db.session.commit()

        #print(f"Profile photo uploaded successfully: {save_path}")
        return jsonify(success=True, message='Profile photo uploaded successfully!',
                       image_url=f"/static/assets/img/team/{filename}")

        #return jsonify(success=True, message='Profile photo uploaded successfully!', image_url=f"/static/assets/img/team/{filename}")
    else:
        #print("Failed to upload profile photo.")
        return jsonify(success=False, message='Failed to upload profile photo.'), 400



@blueprint.route('/user/<user_token>/view_kyc')
@login_required
@permission_required("view_kyc")
def view_kyc(user_token):
    # Logic for viewing KYC
    pass


# Assuming blueprint is defined elsewhere
@blueprint.route('admin/add_me_bro', methods=['GET','POST'])

def add_me_bro():
    # Define the user details
    username = "minaai_hospital"
    password = "Pass@1234"
    mobile = "0123456789"
    email = "minaai_hosptal@gmail.com"
    access = 2  # Assuming 1 corresponds to super admin

    # Create a new user instance
    new_user = Users(
        username=username,
        email=email,
        mobile=mobile,
        password=password,  # Ensure you hash this password
        access=access,
        user_token=str(uuid.uuid4()),  # Generate UUID for user token
        ref=None  # Assuming no B2B reference for this user
    )

    # Add user to the session and commit
    db.session.add(new_user)
    db.session.commit()

    flash(f'User {new_user.username} registered successfully!', 'success')
    return redirect(url_for('admin_blueprint.dashboard'))  # Redirect to the user registration page or another page

def get_user_list(page, per_page):
    # Get all usernames from /etc/passwd
    result = subprocess.run(['cut', '-d:', '-f1', '/etc/passwd'], capture_output=True, text=True)
    users = result.stdout.splitlines()  # Split output into list of usernames

    # Filter users that have a Maildir
    maildir_users = [user for user in users if os.path.exists(f'/home/{user}/Maildir')]

    # Pagination logic
    start = (page - 1) * per_page
    end = start + per_page
    return maildir_users[start:end], len(maildir_users)  # Return the filtered user list and the total count



# Route to change user password
@blueprint.route('/change_password/<username>', methods=['POST'])
@login_required
@permission_required("create_email_access")
def change_password(username):
    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked


    if current_user.is_super_admin():
        new_password = request.form['new_password']
        try:
            subprocess.run(['sudo', 'passwd', username], input=f"{new_password}\n{new_password}".encode())
            flash(f"Password for '{username}' changed successfully!", 'success')
        except Exception as e:
            flash(f"Failed to change password: {str(e)}", 'danger')

    return redirect(url_for('admin_blueprint.create_email_for_user'))

@blueprint.route('/roles_permissions_list', methods=['GET','POST'])
@login_required
@permission_required("role_permission_access")
def roles_permissions_list():
    if current_user.lock_status:  # Check if the user is locked
        return redirect(url_for('admin_blueprint.unlock'))  # Redirect to lock page if locked

    roles = Role.query.all()
    permissions = Permission.query.all()
    users = Users.query.all()
    page = request.args.get('page', 1, type=int)
    pagination = Role.query.order_by(Role.id.asc()).paginate(page=page, per_page=20)

    roleform = RoleForm()  # Form for creating a new role
    if roleform.validate_on_submit():
        new_role = Role(name=roleform.name.data)
        db.session.add(new_role)
        db.session.commit()
        flash('Role created successfully', 'success')
        return redirect(url_for('admin_blueprint.roles_permissions_list'))
    permissionform = PermissionForm()  # Form for creating a new permission
    if permissionform.validate_on_submit():
        new_permission = Permission(name=permissionform.names.data)
        db.session.add(new_permission)
        db.session.commit()
        flash('Permission created successfully', 'success')
        return redirect(url_for('admin_blueprint.roles_permissions_list'))


    AssignRoleform = AssignRoleForm()  # Form to assign role to a user
    AssignRoleform.user_id.choices = [(user.id, user.username) for user in users]
    AssignRoleform.role_id.choices = [(role.id, role.name) for role in roles]

    if AssignRoleform.validate_on_submit():
        user = Users.query.get(AssignRoleform.user_id.data)
        role = Role.query.get(AssignRoleform.role_id.data)
        user.roles.append(role)  # Add role to user

        db.session.commit()
        flash('Role assigned to user successfully', 'success')
        return redirect(url_for('admin_blueprint.roles_permissions_list'))

    assignPermissionform = AssignPermissionForm()
    assignPermissionform.role_id.choices = [(role.id, role.name) for role in roles]
    assignPermissionform.permission_id.choices = [(perm.id, perm.name) for perm in permissions]

    if assignPermissionform.validate_on_submit():
        role = Role.query.get(assignPermissionform.role_id.data)
        permission = Permission.query.get(assignPermissionform.permission_id.data)

        if permission not in role.permissions:
            role.permissions.append(permission)  # Assign permission to the role
            db.session.commit()
            flash(f"Permission '{permission.name}' assigned to role '{role.name}'", "success")
        else:
            flash(f"Permission '{permission.name}' is already assigned to role '{role.name}'", "warning")

        return redirect(url_for('admin_blueprint.roles_permissions_list'))

    return render_template('admin/dashboard/roles_permissions_list.html', roles=roles,
                           permissions=permissions,
                           assignPermissionform=assignPermissionform,
                           permissionform=permissionform,
                           AssignRoleform=AssignRoleform,
                           roleform=roleform,
                           pagination=pagination)


@blueprint.route('/change_current_password', methods=['GET','POST'])
@login_required
@permission_required("change_password_access")
def change_user_password():
    form =PasswordForm()
    user = Users.query.filter_by(id=current_user.id).first()
    #roleform = RoleForm()  # Form for creating a new role
    if form.validate_on_submit():
        user.password = hash_pass(form.password.data)
        #db.session.add(new_role)
        db.session.commit()
        flash('Password created successfully', 'success')
        return redirect(url_for('admin_blueprint.change_user_password'))
    return render_template('admin/dashboard/password_change.html',password_form=form
                          )

#Admin page for minaai start from here
@blueprint.route('/minaai_dashboard', methods=['GET'])
@login_required
def minaai_dashboard():
    total_doctors = Doctors_profiles.query.count()
    total_departments = Department.query.count()
    total_testimonials = Testimonial.query.count()
    total_cashless_providers = Cashless.query.count()
    total_appointments = Appointment.query.count()

    return render_template('admin/admin/minaai-dashboard.html',
                           total_doctors=total_doctors,
                           total_departments=total_departments,
                           total_testimonials=total_testimonials,
                           total_cashless_providers=total_cashless_providers,
                           total_appointments=total_appointments)

import os
from werkzeug.utils import secure_filename
from flask import current_app, request

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@blueprint.route('/update_metadata/<int:doctor_id>', methods=['POST'])
@login_required
def update_metadata(doctor_id):
    form = DoctorMetadataForm()
    metadata = DoctorMetadata.query.filter_by(doctor_id=doctor_id).first()

    doctor_id = request.form.get('doctor_id')
    if not doctor_id or not doctor_id.isdigit():
        flash('Doctor ID is missing or invalid!', 'danger')
        return redirect(url_for('admin_blueprint.doctors'))

    doctor_id = int(doctor_id)

    # Extract uploaded image path from AJAX response
    og_image_path = request.form.get('og_image_path')

    doctor_id = request.form.get('doctor_id')
    if not doctor_id:
        flash('Doctor ID is missing!', 'danger')
        return redirect(url_for('admin_blueprint.doctors'))

    if metadata:
        metadata.main_title = form.main_title.data
        metadata.meta_description = form.meta_description.data
        metadata.meta_keywords = form.meta_keywords.data
        metadata.og_title = form.og_title.data
        metadata.og_description = form.og_description.data
        metadata.og_image = og_image_path
        metadata.twitter_title = form.twitter_title.data
        metadata.twitter_description = form.twitter_description.data
        metadata.canonical_url = form.canonical_url.data
    else:
        metadata = DoctorMetadata(
            doctor_id=doctor_id,
            main_title=form.main_title.data,
            meta_description=form.meta_description.data,
            meta_keywords=form.meta_keywords.data,
            og_title=form.og_title.data,
            og_description=form.og_description.data,
            og_image=og_image_path,
            twitter_title=form.twitter_title.data,
            twitter_description=form.twitter_description.data,
            canonical_url=form.canonical_url.data
        )
        db.session.add(metadata)

    db.session.commit()
    flash('Metadata updated successfully!', 'success')
    return redirect(url_for('admin_blueprint.doctors'))


@blueprint.route('/upload_meta_image/<int:doctor_id>', methods=['POST'])
@login_required
def upload_meta_image(doctor_id):
    if 'og_image' not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files['og_image']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    # Ensure valid file extension
    if file and allowed_file(file.filename):
        # Extract file extension
        file_ext = os.path.splitext(file.filename)[1]  # .jpg, .png, etc.
        filename = f"meta_{doctor_id}{file_ext}"

        # Define upload path
        upload_folder = os.path.join(current_app.root_path, 'static/assets_jaikalki/assets_minaai/images/uploads/og_images')
        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)
        # Return the path for database storage
        return jsonify({"image_path": f"/apps/static/assets_jaikalki/assets_minaai/images/uploads/og_images/{filename}"})

    return jsonify({"error": "Invalid file type"}), 400


@blueprint.route('/doctors', methods=["GET", 'POST'])
@login_required
def doctors():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    search_query = request.args.get('search', '')

    query = db.session.query(
        Doctors_profiles.id,
        Doctors_profiles.name,
        Doctors_profiles.email,
        Doctors_profiles.degree,
        Doctors_profiles.speciality,
        Doctors_profiles.experience,
        Doctors_profiles.description,
        Doctors_profiles.department_id,
        Department.category.label("department_name"),
        DoctorMetadata.meta_description,
        DoctorMetadata.meta_keywords,
        DoctorMetadata.og_title,
        DoctorMetadata.og_description,
        DoctorMetadata.og_image,
        DoctorMetadata.twitter_title,
        DoctorMetadata.twitter_description,
        DoctorMetadata.canonical_url
    ).outerjoin(Department, Doctors_profiles.department_id == Department.id
    ).outerjoin(DoctorMetadata, Doctors_profiles.id == DoctorMetadata.doctor_id)

    # ✅ Apply search filter
    if search_query:
        query = query.filter(Doctors_profiles.name.ilike(f'%{search_query}%'))

    doctors = query.paginate(page=page, per_page=per_page)

    # Doctor Form
    form = DoctorForm()
    form.department_id.choices = [(dept.id, dept.category) for dept in Department.query.all()]

    # Metadata Form
    metadata_form = DoctorMetadataForm()

    # Handle Doctor Form Submission
    if form.validate_on_submit():
        try:
            doctor = Doctors_profiles(
                name=form.name.data,
                email=form.email.data,
                degree=form.degree.data,
                speciality=form.speciality.data,
                experience=form.experience.data,
                description=form.description.data,
                user_id=current_user.id,
                department_id=form.department_id.data
            )
            db.session.add(doctor)
            db.session.commit()
            flash('Doctor added successfully!', 'success')
            return redirect(url_for('admin_blueprint.doctors'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    # Handle Metadata Form Submission
    if metadata_form.validate_on_submit():
        doctor_id = request.form.get('doctor_id')
        metadata = DoctorMetadata.query.filter_by(doctor_id=doctor_id).first()

        if metadata:
            # Update existing metadata
            metadata.meta_description = metadata_form.meta_description.data
            metadata.meta_keywords = metadata_form.meta_keywords.data
            metadata.og_title = metadata_form.og_title.data
            metadata.og_description = metadata_form.og_description.data
            metadata.og_image = metadata_form.og_image.data
            metadata.twitter_title = metadata_form.twitter_title.data
            metadata.twitter_description = metadata_form.twitter_description.data
            metadata.canonical_url = metadata_form.canonical_url.data
        else:
            # Create new metadata
            metadata = DoctorMetadata(
                doctor_id=doctor_id,
                meta_description=metadata_form.meta_description.data,
                meta_keywords=metadata_form.meta_keywords.data,
                og_title=metadata_form.og_title.data,
                og_description=metadata_form.og_description.data,
                og_image=metadata_form.og_image.data,
                twitter_title=metadata_form.twitter_title.data,
                twitter_description=metadata_form.twitter_description.data,
                canonical_url=metadata_form.canonical_url.data
            )
            db.session.add(metadata)

        db.session.commit()
        flash('Metadata updated successfully!', 'success')
        return redirect(url_for('admin_blueprint.doctors'))

    return render_template(
        '/admin/admin/doctors.html',
        doctors=doctors,
        form=form,
        metadata_form=metadata_form,
        search_query=search_query
    )


@blueprint.route('/edit/<int:id>', methods=['POST'])
@login_required
def edit_doctor(id):
    doctor = Doctors_profiles.query.get_or_404(id)
    form = DoctorForm(obj=doctor)

    # ✅ Populate departments dynamically
    form.department_id.choices = [(dept.id, dept.category) for dept in Department.query.all()]

    if form.validate_on_submit():
        try:
            doctor.name = form.name.data
            doctor.email = form.email.data
            doctor.degree = form.degree.data
            doctor.speciality = form.speciality.data
            doctor.experience = form.experience.data
            doctor.description = form.description.data
            doctor.department_id = form.department_id.data
            db.session.commit()
            flash('Doctor updated successfully!', 'success')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return redirect(url_for('admin_blueprint.doctors'))

@blueprint.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_doctor(id):
    try:
        doctor = Doctors_profiles.query.get_or_404(id)
        db.session.delete(doctor)
        db.session.commit()
        flash('Doctor deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_blueprint.doctors'))

#department
@blueprint.route('/department', methods=['GET', 'POST'])
@login_required
def manage_department():
    form = DepartmentForm()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    search_query = request.args.get('search', '').strip()  # Capture search query

    # Filter departments based on search query
    departments = Department.query
    if search_query:
        departments = departments.filter(Department.category.ilike(f'%{search_query}%'))

    # Paginate results
    departments = departments.paginate(page=page, per_page=per_page)

    if form.validate_on_submit():
        if form.submit.data:  # Create new department
            new_department = Department(
                category=form.category.data,
                description=form.description.data,
            )
            db.session.add(new_department)
            db.session.commit()
            flash('Department added successfully!', 'success')
            return redirect(url_for('admin_blueprint.manage_department'))

    return render_template('/admin/admin/department.html',
                           form=form,
                           departments=departments,
                           search_query=search_query)

@blueprint.route('/edit_department/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_department(id):
    department = Department.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    # limit = request.args.get('limit', 10, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    departments = Department.query.paginate(page=page, per_page=per_page)  # Fetch all departments for display

    form = DepartmentForm(obj=department)

    if form.validate_on_submit():
        department.category = form.category.data
        department.description = form.description.data
        db.session.commit()
        flash('Department updated successfully!', 'success')
        return redirect(url_for('admin_blueprint.manage_department'))
    return render_template('/admin/admin/department_list.html', form=form, departments=departments, department=department)

@blueprint.route('/delete_department/<int:id>', methods=['GET', 'POST'])
@login_required
def delete_department(id):
    department = Department.query.get_or_404(id)

    db.session.delete(department)
    db.session.commit()
    flash('Department deleted successfully!', 'success')
    return redirect(url_for('admin_blueprint.manage_department'))

#testimonials
@blueprint.route('/testimonials', methods=["GET", "POST"])
@login_required
def testimonials():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    testimonials = Testimonial.query.paginate(page=page, per_page=per_page)

    form = TestimonialForm()

    if form.validate_on_submit():
        try:
            new_testimonial = Testimonial(
                user_id=current_user.id,  # ✅ Automatically assign the logged-in user
                patient_name=form.patient_name.data,
                feedback=form.feedback.data,
                rating=form.rating.data,
            )
            db.session.add(new_testimonial)
            db.session.commit()
            flash('Testimonial added successfully!', 'success')
            return redirect(url_for('admin_blueprint.testimonials'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return render_template('/admin/admin/testimonials.html', testimonials=testimonials, form=form)

@blueprint.route('/edit_testimonial/<int:id>', methods=["POST"])
@login_required
def edit_testimonial(id):
    testimonial = Testimonial.query.get_or_404(id)
    form = TestimonialForm(obj=testimonial)

    if form.validate_on_submit():
        try:
            testimonial.user_id = testimonial.user_id or current_user.id  # ✅ Preserve or set user
            testimonial.patient_name = form.patient_name.data
            testimonial.feedback = form.feedback.data
            testimonial.rating = form.rating.data
            db.session.commit()
            flash('Testimonial updated successfully!', 'success')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return redirect(url_for('admin_blueprint.testimonials'))

@blueprint.route('/delete_testimonial/<int:id>', methods=["POST"])
@login_required
def delete_testimonial(id):
    testimonial = Testimonial.query.get_or_404(id)

    try:
        db.session.delete(testimonial)
        db.session.commit()
        flash('Testimonial deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')

    return redirect(url_for('admin_blueprint.testimonials'))

# Cashless
@blueprint.route('/cashless')
@login_required
def cashless():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)  # Dynamic pagination size
    cashless = Cashless.query.paginate(page=page, per_page=per_page, error_out=False)
    form = CashlessForm()
    return render_template('/admin/admin/cashless.html', cashless=cashless, form=form)

@blueprint.route('/add_cashless', methods=[ 'POST'])
@login_required
def add_cashless():
    form = CashlessForm()
    try:
        if form.validate_on_submit():
            cashless = Cashless(
                company_name=form.company_name.data,
                links=form.links.data,
                description=form.description.data,
                user_id=current_user.id
            )
            db.session.add(cashless)
            db.session.commit()
            flash('Cashless added successfully!', 'success')
            return redirect(url_for('admin_blueprint.cashless'))
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return render_template('/admin/admin/cashless.html', cashless=cashless, form=form)

@blueprint.route('/edit_cashless/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_cashless(id):
    cashless =Cashless.query.get_or_404(id)
    form = CashlessForm(obj=cashless)
    try:
        if form.validate_on_submit():
            cashless.company_name = form.company_name.data
            cashless.links = form.links.data
            cashless.description = form.description.data
            db.session.commit()
            flash('Cashless updated successfully!', 'success')
            return redirect(url_for('admin_blueprint.cashless'))
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_blueprint.cashless'))

@blueprint.route('/delete_cashless/<int:id>', methods=['POST'])
@login_required
def delete_cashless(id):
    try:
        cashless = Cashless.query.get_or_404(id)
        db.session.delete(cashless)
        db.session.commit()
        flash('Cashless deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_blueprint.cashless'))

@blueprint.route('/appointments', methods=['GET'])
@login_required
def appointments():
    page = request.args.get(get_page_parameter(), type=int, default=1)
    per_page = 10  # Number of items per page
    search_query = request.args.get('search', '').strip()  # Capture search query

    # Base query
    appointments_query = db.session.query(Appointment).join(Doctors_profiles).join(Department)

    # Filter by search query
    if search_query:
        appointments_query = appointments_query.filter(
            db.or_(
                Appointment.patient_name.ilike(f'%{search_query}%'),
                Doctors_profiles.name.ilike(f'%{search_query}%'),
                Department.category.ilike(f'%{search_query}%')
            )
        )

    # Paginate filtered results
    appointments_query = appointments_query.paginate(page=page, per_page=per_page, error_out=False)

    doctors = Doctors_profiles.query.all()
    departments = Department.query.all()

    appointment_list = []
    for appt in appointments_query.items:
        department = Department.query.get(appt.department_id)
        doctor = Doctors_profiles.query.get(appt.doctor_id)

        appointment_list.append({
            "id": appt.id,
            "patient_name": appt.patient_name,
            "patient_email": appt.patient_email,
            "patient_phone": appt.patient_phone,
            "date": appt.date.strftime("%Y-%m-%d"),
            "time": appt.date.strftime("%H:%M"),
            "visited_before": "Yes" if appt.visited_before else "No",
            "department": department.category if department else "N/A",
            "doctor_id": doctor.id if doctor else None,
            "doctor_name": doctor.name if doctor else "N/A",
            "description": appt.message
        })

    pagination = Pagination(page=page, total=appointments_query.total, per_page=per_page, css_framework='bootstrap4')

    form = AppointmentForm()
    form.department_id.choices = [(d.id, d.category) for d in departments]
    form.doctor_id.choices = [(d.id, d.name) for d in doctors]

    return render_template(
        'admin/admin/appointment.html',
        appointments=appointment_list,
        form=form,
        doctors=doctors,
        pagination=pagination,
        search_query=search_query
    )

@blueprint.route('/add_appointment', methods=['GET', 'POST'])
@login_required
def add_appointment():
    form = AppointmentForm()

    if form.doctor_id.choices == [("", "No doctors available")]:
        flash("No doctors available. Please add a doctor first.", "warning")

    if form.validate_on_submit():
        new_appointment = Appointment(
            department_id=form.department_id.data,
            doctor_id=form.doctor_id.data,
            visited_before=form.visited_before.data,
            date=form.date.data,
            patient_name=form.patient_name.data,
            patient_email=form.patient_email.data,
            patient_phone=form.patient_phone.data,
            message=form.message.data,
            user_id=current_user.id
        )
        db.session.add(new_appointment)
        db.session.commit()
        flash('Appointment added successfully!', 'success')
        return redirect(url_for('admin_blueprint.appointments'))

    return render_template('admin/admin/appointment.html', form=form)

@blueprint.route('/edit_appointment/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_appointment(id):
    """Edit an appointment by ID."""
    appointment = Appointment.query.get_or_404(id)

    # Ensure we get correct values
    appointment.patient_name = request.form.get('patient_name')
    appointment.doctor_id = int(request.form.get('doctor_id'))  # Correct doctor selection

    # Correctly update the date field
    appointment.date = request.form.get('date')

    appointment.message = request.form.get('description', '')

    db.session.commit()
    flash('Appointment updated successfully!', 'success')

    return redirect(url_for('admin_blueprint.appointments'))

@blueprint.route('/delete_appointment/<int:id>', methods=['POST'])
@login_required
def delete_appointment(id):
    """Delete an appointment by ID."""
    appointment = Appointment.query.get_or_404(id)
    db.session.delete(appointment)
    db.session.commit()
    flash('Appointment deleted successfully!', 'success')
    return redirect(url_for('admin_blueprint.appointments'))

# Get absolute path for doctor upload directory

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def add_or_update_doctor_image(doctor_id, file):
    if file and allowed_file(file.filename):
        filename = secure_filename(f"doctor_{doctor_id}.{file.filename.rsplit('.', 1)[1].lower()}")
        #filepath = os.path.join(MINAAI_ROOT, filename)
        filepath = os.path.join('apps', 'static', 'assets_jaikalki', 'assets_minaai', 'images', "uploads", filename)

        # Check if doctor already has an image
        existing_image = DoctorImage.query.filter_by(doctor_id=doctor_id).first()

        if existing_image:
            old_filepath = existing_image.image_url
            if old_filepath and os.path.exists(old_filepath):
                os.remove(old_filepath)  # Delete old image file

            existing_image.image_url = filepath  # Update new image path
        else:
            new_image = DoctorImage(doctor_id=doctor_id, image_url=filepath)
            db.session.add(new_image)

        # Save the new file
        try:
            file.save(filepath)
            db.session.commit()
            return {"message": "Doctor image uploaded successfully.", "status": "success", "image_path": "/" + filepath}
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating image: {str(e)}", "status": "error"}
    else:
        return {"message": "Invalid file format.", "status": "error"}




@blueprint.route('/upload_doctor_image', methods=['POST'])
@login_required
def upload_doctor_image():
    if 'file' not in request.files:
        return jsonify({"message": "No file uploaded.", "status": "error"})

    file = request.files['file']
    doctor_id = request.form.get('doctor_id')

    if not doctor_id:
        return jsonify({"message": "Doctor ID is required.", "status": "error"})

    response = add_or_update_doctor_image(doctor_id, file)
    return jsonify(response)

# Get absolute path for department upload directory

def add_or_update_department_image(department_id, file):
    if file and allowed_file(file.filename):
        filename = secure_filename(f"department_{department_id}.{file.filename.rsplit('.', 1)[1].lower()}")
        #filepath = os.path.join(MINAAI_ROOT, filename)
        filepath = os.path.join('apps', 'static', 'assets_jaikalki', 'assets_minaai', 'images', "uploads", filename)

        # Check if doctor already has an image
        existing_image = DepartmentImage.query.filter_by(department_id=department_id).first()

        if existing_image:
            old_filepath = existing_image.image_url
            if old_filepath and os.path.exists(old_filepath):
                os.remove(old_filepath)  # Delete old image file

            existing_image.image_url = filepath  # Update new image path
        else:
            new_image = DepartmentImage(department_id=department_id, image_url=filepath)
            db.session.add(new_image)

        # Save the new file
        try:
            file.save(filepath)
            db.session.commit()
            return {"message": "Department image uploaded successfully.", "status": "success", "image_path": "/" + filepath}
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating image: {str(e)}", "status": "error"}
    else:
        return {"message": "Invalid file format.", "status": "error"}


@blueprint.route('/upload_department_image', methods=['POST'])
@login_required
def upload_department_image():
    if 'file' not in request.files:
        flash("No file uploaded.", "error")
        return redirect(request.referrer)

    file = request.files['file']
    department_id = request.form.get('department_id')

    if not department_id:
        flash("Department ID is required.", "error")
        return redirect(request.referrer)

    response = add_or_update_department_image(department_id, file)

    flash(response["message"], response["status"])
    return redirect(request.referrer)  # Redirect back to the previous page

# testimonial

def add_or_update_testimonial_image(testimonial_id, file):
    if file and allowed_file(file.filename):
        filename = secure_filename(f"testimonial_{testimonial_id}.{file.filename.rsplit('.', 1)[1].lower()}")

        # Ensure upload directory exists
        static_dir = os.path.join(current_app.root_path, 'static', 'assets_jaikalki', 'assets_minaai', 'images',
                                  "uploads")
        os.makedirs(static_dir, exist_ok=True)

        filepath = os.path.join(static_dir, filename)  # Full system path
        web_path = f"/static/assets_jaikalki/assets_minaai/images/uploads/{filename}"  # Web path

        # Ensure testimonial exists
        testimonial_exists = Testimonial.query.get(testimonial_id)
        if not testimonial_exists:
            return {"message": "Testimonial ID does not exist.", "status": "error"}

        # Check if testimonial already has an image
        existing_image = TestimonialImage.query.filter_by(testimonial_id=testimonial_id).first()

        if existing_image:
            old_filepath = existing_image.image_url
            old_image_path = os.path.join(current_app.root_path, old_filepath.lstrip('/'))

            # Delete old image file if exists
            if old_filepath and os.path.exists(old_image_path):
                os.remove(old_image_path)

            existing_image.image_url = web_path  # Update new image path
        else:
            new_image = TestimonialImage(testimonial_id=testimonial_id, image_url=web_path)
            db.session.add(new_image)

        # Save the new file
        try:
            file.save(filepath)
            db.session.commit()
            return {"message": "Testimonial image uploaded successfully.", "status": "success", "image_path": web_path}
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating image: {str(e)}", "status": "error"}
    else:
        return {"message": "Invalid file format.", "status": "error"}

@blueprint.route('/upload_testimonial_image', methods=['POST'])
@login_required
def upload_testimonial_image():
    if 'file' not in request.files:
        return jsonify({"message": "No file uploaded.", "status": "error"})

    file = request.files['file']
    try:
        testimonial_id = int(request.form.get('testimonial_id'))
    except ValueError:
        return jsonify({"message": "Invalid Testimonial ID.", "status": "error"})


    response = add_or_update_testimonial_image(testimonial_id, file)
    flash(response["message"], response["status"])
    return redirect(request.referrer)  # Redirect back to the previous page

# cashless
def add_or_update_cashless_image(cashless_id, file):
    if file and allowed_file(file.filename):
        filename = secure_filename(f"cashless_{cashless_id}.{file.filename.rsplit('.', 1)[1].lower()}")

        # Ensure upload directory exists
        static_dir = os.path.join(current_app.root_path, 'static', 'assets_jaikalki', 'assets_minaai', 'images', "uploads")
        os.makedirs(static_dir, exist_ok=True)

        filepath = os.path.join(static_dir, filename)  # Full system path
        web_path = f"/static/assets_jaikalki/assets_minaai/images/uploads/{filename}"  # Web path

        # Ensure testimonial exists
        cashless_exists = Cashless.query.get(cashless_id)
        if not cashless_exists:
            return {"message": "Cashless ID does not exist.", "status": "error"}

        # Check if testimonial already has an image
        existing_image = CashlessImage.query.filter_by(cashless_id=cashless_id).first()

        if existing_image:
            old_filepath = existing_image.image_url
            old_image_path = os.path.join(current_app.root_path, old_filepath.lstrip('/'))

            # Delete old image file if exists
            if old_filepath and os.path.exists(old_image_path):
                os.remove(old_image_path)

            existing_image.image_url = web_path  # Update new image path
        else:
            new_image = CashlessImage(cashless_id=cashless_id, image_url=web_path)
            db.session.add(new_image)

        # Save the new file
        try:
            file.save(filepath)
            db.session.commit()
            return {"message": "Cashless image uploaded successfully.", "status": "success", "image_path": web_path}
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating image: {str(e)}", "status": "error"}
    else:
        return {"message": "Invalid file format.", "status": "error"}


@blueprint.route('/upload_cashless_image', methods=['POST'])
@login_required
def upload_cashless_image():
    if 'file' not in request.files:
        return jsonify({"message": "No file uploaded.", "status": "error"})

    file = request.files['file']
    try:
        cashless_id = int(request.form.get('cashless_id'))
    except ValueError:
        return jsonify({"message": "Invalid Cashless ID.", "status": "error"})


    response = add_or_update_cashless_image(cashless_id, file)
    flash(response["message"], response["status"])
    return redirect(request.referrer)  # Redirect back to the previous page



#blogs
@blueprint.route('/upload-blog', methods=['GET', 'POST'])
@login_required
def upload_blog():
    form = BlogForm()
    if form.validate_on_submit():
        UPLOAD_FOLDER = os.path.join(current_app.root_path, 'static', 'assets_jaikalki', 'assets_minaai', "images",
                                     'uploads', 'blogs')

        new_blog = Blog(
            title=form.title.data,
            content1=form.content1.data,
            content2=form.content2.data,
            content3=form.content3.data,
            content4=form.content4.data,
            banner_image='temp_banner',
            normal_image1='temp_normal',
            normal_image2='temp_normal',
            normal_image3='temp_normal'
        )
        db.session.add(new_blog)
        db.session.commit()

        blog_id = new_blog.id
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        # File Handling
        banner_image = form.banner_image.data
        normal_image1 = form.normal_image1.data
        normal_image2 = form.normal_image2.data
        normal_image3 = form.normal_image3.data

        # Handle banner image
        if banner_image and allowed_file(banner_image.filename):
            banner_ext = banner_image.filename.rsplit('.', 1)[1].lower()
            banner_filename = f'banner_{blog_id}.{banner_ext}'
            banner_image.save(os.path.join(UPLOAD_FOLDER, banner_filename))
            new_blog.banner_image = banner_filename

        # Handle normal image 1
        if normal_image1 and allowed_file(normal_image1.filename):
            normal_ext1 = normal_image1.filename.rsplit('.', 1)[1].lower()
            normal_filename1 = f'normal1_{blog_id}.{normal_ext1}'
            normal_image1.save(os.path.join(UPLOAD_FOLDER, normal_filename1))
            new_blog.normal_image1 = normal_filename1

        # Handle normal image 2
        if normal_image2 and allowed_file(normal_image2.filename):
            normal_ext2 = normal_image2.filename.rsplit('.', 1)[1].lower()
            normal_filename2 = f'normal2_{blog_id}.{normal_ext2}'
            normal_image2.save(os.path.join(UPLOAD_FOLDER, normal_filename2))
            new_blog.normal_image2 = normal_filename2

        # Handle normal image 3
        if normal_image3 and allowed_file(normal_image3.filename):
            normal_ext3 = normal_image3.filename.rsplit('.', 1)[1].lower()
            normal_filename3 = f'normal3_{blog_id}.{normal_ext3}'
            normal_image3.save(os.path.join(UPLOAD_FOLDER, normal_filename3))
            new_blog.normal_image3 = normal_filename3

        db.session.commit()

        flash('Blog uploaded successfully!', 'success')
        return redirect(url_for('admin_blueprint.upload_blog'))

    blogs = Blog.query.all()

    return render_template('admin/admin/upload_blog.html', form=form, ckeditor=True, blogs=blogs)


@blueprint.route('/edit-blog/<int:blog_id>', methods=['GET', 'POST'])
@login_required
def edit_blog(blog_id):
    blog = Blog.query.get_or_404(blog_id)
    form = BlogForm(obj=blog)

    if form.validate_on_submit():
        # Update title and content
        blog.title = form.title.data
        blog.content1 = form.content1.data
        blog.content2 = form.content2.data
        blog.content3 = form.content3.data
        blog.content4 = form.content4.data

        # Remove banner image if checkbox is selected
        if 'remove_banner' in request.form and blog.banner_image:
            os.remove(os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                blog.banner_image
            ))
            blog.banner_image = "None"

        # Remove normal images if checkbox is selected
        if 'remove_normal1' in request.form and blog.normal_image1:
            os.remove(os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                blog.normal_image1
            ))
            blog.normal_image1 = "None"

        if 'remove_normal2' in request.form and blog.normal_image2:
            os.remove(os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                blog.normal_image2
            ))
            blog.normal_image2 = "None"

        if 'remove_normal3' in request.form and blog.normal_image3:
            os.remove(os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                blog.normal_image3
            ))
            blog.normal_image3 = "None"

        # Handle new image uploads
        if form.banner_image.data:
            banner_image = form.banner_image.data
            banner_ext = banner_image.filename.rsplit('.', 1)[1].lower()
            banner_filename = f'banner_{blog.id}.{banner_ext}'
            banner_path = os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                banner_filename
            )
            banner_image.save(banner_path)
            blog.banner_image = banner_filename

        if form.normal_image1.data:
            normal_image1 = form.normal_image1.data
            normal_ext1 = normal_image1.filename.rsplit('.', 1)[1].lower()
            normal_filename1 = f'normal1_{blog.id}.{normal_ext1}'
            normal_path1 = os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                normal_filename1
            )
            normal_image1.save(normal_path1)
            blog.normal_image1 = normal_filename1

        if form.normal_image2.data:
            normal_image2 = form.normal_image2.data
            normal_ext2 = normal_image2.filename.rsplit('.', 1)[1].lower()
            normal_filename2 = f'normal2_{blog.id}.{normal_ext2}'
            normal_path2 = os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                normal_filename2
            )
            normal_image2.save(normal_path2)
            blog.normal_image2 = normal_filename2

        if form.normal_image3.data:
            normal_image3 = form.normal_image3.data
            normal_ext3 = normal_image3.filename.rsplit('.', 1)[1].lower()
            normal_filename3 = f'normal3_{blog.id}.{normal_ext3}'
            normal_path3 = os.path.join(
                current_app.root_path,
                'static',
                'assets_jaikalki',
                'assets_minaai',
                'images',
                'uploads',
                'blogs',
                normal_filename3
            )
            normal_image3.save(normal_path3)
            blog.normal_image3 = normal_filename3

        db.session.commit()
        flash('Blog updated successfully!', 'success')
        return redirect(url_for('admin_blueprint.upload_blog'))

    return render_template('admin/admin/edit_blog.html', form=form, blog=blog)


@blueprint.route('/delete-blog/<int:blog_id>', methods=['POST'])
@login_required
def delete_blog(blog_id):
    blog = Blog.query.get_or_404(blog_id)

    # Remove images from the uploads folder
    UPLOAD_FOLDER = os.path.join(current_app.root_path, 'static', 'assets_jaikalki', 'assets_minaai', "images",
                                 'uploads', 'blogs')
    if blog.normal_image1:
        normal_path1 = os.path.join(UPLOAD_FOLDER, blog.normal_image1)
        if os.path.exists(normal_path1):
            os.remove(normal_path1)

    if blog.normal_image2:
        normal_path2 = os.path.join(UPLOAD_FOLDER, blog.normal_image2)
        if os.path.exists(normal_path2):
            os.remove(normal_path2)

    if blog.normal_image3:
        normal_path3 = os.path.join(UPLOAD_FOLDER, blog.normal_image3)
        if os.path.exists(normal_path3):
            os.remove(normal_path3)

    # Delete the blog from the database
    db.session.delete(blog)
    db.session.commit()

    flash('Blog deleted successfully!', 'success')
    return redirect(url_for('admin_blueprint.upload_blog'))