# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
import random
from functools import wraps

from flask import Flask, render_template, redirect, request, session, url_for, flash, jsonify, current_app, \
    send_from_directory
from flask_login import login_user, current_user, login_required
from apps import db
from apps.common.util import get_doctors
from apps.home import blueprint
from apps.home.forms import *
from apps.common.models import *
from flask import render_template, request
from flask_login import login_required, current_user
from jinja2 import TemplateNotFound
from flask_cors import cross_origin
from flask_mail import Message
from apps import mail
import os

domain_directory_map = {
    "jaikalki.in": "minaai",
    "jaikalki.com": "minaai",
    "www.jaikalki.in": "minaai",
    "www.jaikalki.com": "minaai",
    "gravitydigi.in": "home",
    "gravitydigi.com": "home",
    "www.gravitydigi.in": "home",
    "www.gravitydigi.com": "home",
    "localhost": "minaai",  # Localhost support
    "127.0.0.1": "minaai",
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
        base_directory = domain_directory_map.get(current_host, "minaai")  # Default to "home" if not matched

        # Construct the path for the default index template
        default_template = f"{base_directory}/index.html"

        # Debug log (optional)
        # print(f"Rendering default template: {default_template} for host: {current_host}")

        form = CallbackForm()
        return render_template(default_template, segment='index', form=form)

    except TemplateNotFound:
        # Debug log (optional)
        # print(f"Template not found for default route")
        return render_template('minaai/404.html' ), 404
    except Exception as e:
        # Debug log (optional)
        # print(f"Error occurred: {e}")
        return render_template('minaai/404.html'), 500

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
        base_directory = domain_directory_map.get(current_host, "minaai")  # Default to "home" if not matched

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
        return render_template('minaai/404.html'), 404
    except Exception as e:
        # Debug log (optional)
        # print(f"Error occurred: {e}")
        return render_template('minaai/404.html'), 500

# Helper - Extract current page name from request
def get_segment(request):
    try:
        segment = request.path.split('/')[-1]
        if segment == '':
            segment = 'index'
        return segment
    except:
        return None


#Minaai Project Starts here
@blueprint.route('/get_doctors', methods=['GET'])
def get_doctors():
    """Fetch all doctors and return their id and name."""
    doctors = Doctors_profiles.query.all()
    doctor_list = [{"id": doctor.id, "name": doctor.name, "department":doctor.department.category} for doctor in doctors]
    #print("Doctor List:", doctor_list)  # Debugging print
    return jsonify(doctor_list)

@blueprint.route('/get_departments', methods=['GET'])
def get_departments():
    """Fetch all departments and return for dropdown selection."""
    departments = Department.query.all()
    department_list = [{"id": dept.id, "category": dept.category} for dept in departments]
    #print("Department List:", department_list)  # Debugging print
    return jsonify(department_list)

@blueprint.route('/submit_appointment', methods=['POST'])
def submit_appointment():
    """Handle appointment form submission."""

    # Get form data
    department_id = request.form.get('department')
    doctor_id = request.form.get('doctor')
    visited_before = True
    date = request.form.get('date')
    name = request.form.get('name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    message = request.form.get('message')
    math_answer = request.form.get('math_answer')
    correct_answer = request.form.get('correct_answer')
    query_department = Department.query.filter_by(category=department_id).first()
    doctor_name = Doctors_profiles.query.get(doctor_id).name if doctor_id else "Unknown Doctor"

    # Ensure department_id is properly assigned
    if query_department:
        department_id = query_department.id
    else:
        department_id = 3

    # Validate Math Problem
    if str(math_answer) != str(correct_answer):
        return jsonify({"status": "error", "message": "Math problem answer is incorrect!"})

    # Create new Appointment object
    new_appointment = Appointment(
        department_id=department_id,
        doctor_id=doctor_id,
        visited_before=visited_before,
        date=date,
        patient_name=name,
        patient_email=email,
        patient_phone=phone,
        message=message,
        user_id=1
    )

    try:
        # Save to database
        db.session.add(new_appointment)
        db.session.commit()

        # Send Email Notification
        msg = Message(
            subject=f'New Appointment Scheduled for {name}',
            #recipients=['office.jaikalki@gmail.com'],
            recipients=['drgangwanidinesh@gmail.com'],
            body=f"""
            New Appointment Details:

            Name: {name}
            Email: {email}
            Phone: {phone}
            Date: {date}
            Doctor: {doctor_name}
            Message: {message}
            """
        )
        mail.send(msg)

        return jsonify({"status": "success", "message": "Appointment successfully scheduled!"})

    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": "An error occurred. Please try again."})

#use this to test mail configration
# @blueprint.route('/test_email')
# def test_email():
#     try:
#         msg = Message('Test Email',
#                       recipients=['office.jaikalki@gmail.com'],
#                       body='This is a test email.')
#         mail.send(msg)
#         return "Email sent successfully!"
#     except Exception as e:
#         print(e)
#         return f"Error: {e}"

@blueprint.route('/doctors-list', methods=['GET'])
def doctors_list():
    doctors = (
        db.session.query(
            Doctors_profiles.id,
            Doctors_profiles.name,
            Doctors_profiles.email,
            Doctors_profiles.degree,
            Doctors_profiles.speciality,
            Doctors_profiles.experience,
            Doctors_profiles.description,
            Doctors_profiles.token,
            Department.category.label("department_name"),
        )
        .outerjoin(Department, Doctors_profiles.department_id == Department.id)
        .all()
    )

    # Convert the query result to a list of dictionaries and add profile_image path
    doctors_with_images = []
    for doctor in doctors:
        profile_image = f"assets_jaikalki/assets_minaai/images/uploads/doctor_{doctor.id}.png"
        doctor_dict = doctor._asdict()  # Convert named tuple to dictionary
        doctor_dict["profile_image"] = profile_image  # Set profile image path
        doctors_with_images.append(doctor_dict)
    return render_template('/minaai/doctors_list.html', doctors=doctors_with_images)

@blueprint.context_processor
def inject_doctors_index():
    doctors = (
        db.session.query(
            Doctors_profiles.id,
            Doctors_profiles.name,
            Doctors_profiles.token,
            Doctors_profiles.speciality,
            DoctorImage.image_url
        )
        .outerjoin(DoctorImage, DoctorImage.doctor_id == Doctors_profiles.id)
        .order_by(db.func.random())
        .limit(4)
        .all()
    )

    formatted_doctors = [
        {
            "name": doctor.name,
            "speciality": doctor.speciality,
            "image_url": (
                url_for('static',
                        filename=doctor.image_url.replace("\\", "/").replace("apps/static/", "").replace(".jpg",".png"))
                if doctor.image_url
                else url_for('static', filename='assets_minaai/images/minai-logo.png')
            ),

            "profile_link": f"/doctor/{doctor.token}"
        }
        for doctor in doctors
    ]

    return {"top_doctors": formatted_doctors}

@blueprint.context_processor
def inject_departments():
    departments = db.session.query(
        Department.id,
        Department.category,
        Department.token  # Token for profile links
    ).all()

    # Prepare department data with image paths
    department_data = [{
        'id': dept.id,
        'category': dept.category,
        'token': dept.token,
        'profile_image': f"assets_jaikalki/assets_minaai/images/uploads/department_{dept.id}.jpg"
    } for dept in departments]

    return dict(departments=department_data)

@blueprint.context_processor
def inject_doctors():
    doctors = (
        db.session.query(
            Doctors_profiles.id,
            Doctors_profiles.name,
            Doctors_profiles.token,
            Doctors_profiles.speciality,
            Department.category.label("department_name"),
        )
        .outerjoin(Department, Doctors_profiles.department_id == Department.id)
        .all()
    )

    doctors_by_department = {}
    for doctor in doctors:
        profile_link = f"/doctor/{doctor.token}"

        if doctor.department_name not in doctors_by_department:
            doctors_by_department[doctor.department_name] = []

        doctors_by_department[doctor.department_name].append({
            "name": doctor.name,
            "profile_link": profile_link
        })

    return {'doctors_by_department': doctors_by_department}  # Now available in all templates

@blueprint.context_processor
def inject_testimonials():
    testimonials = (
        db.session.query(
            Testimonial.patient_name,
            Testimonial.feedback,
            Testimonial.rating,
            Testimonial.created_at,
        TestimonialImage.image_url  # Join image URL
    )
        .outerjoin(TestimonialImage, Testimonial.id == TestimonialImage.testimonial_id)  # Ensure correct join
        .order_by(Testimonial.created_at.desc())  # Latest testimonials first
        .limit(5)  # Fetch only the available entries (up to 5)
        .all()
    )

    formatted_testimonials = [
        {
            "patient_name": t.patient_name,
            "feedback": t.feedback,
            "rating": t.rating,
            "created_at": t.created_at.strftime('%b %d, %Y'),
            "image_url": t.image_url if t.image_url else "{{ config.JAIKALKI_ROOT }}/assets_minaai/minaai-image/IMG20250212181859.jpg"  # Default avatar fallback
        }
        for t in testimonials
    ]

    return {"latest_testimonials": formatted_testimonials}  # Available in all templates

@blueprint.context_processor
def inject_cashless_providers():
    cashless_providers = (
        db.session.query(
            Cashless.company_name,
            Cashless.links,
            Cashless.description,
        CashlessImage.image_url  # Add image_url here

    )
        .outerjoin(CashlessImage, Cashless.id == CashlessImage.cashless_id)  # Ensure image is fetched
        .order_by(Cashless.company_name)
        .all()
    )

    formatted_providers = [
        {
            "company_name": provider.company_name,
            "links": provider.links if provider.links else "#",
            "description": provider.description,
            "image": provider.image_url if provider.image_url else "/static/default_provider.png"# Ensure default fallback
        }
        for provider in cashless_providers
    ]

    return {"cashless_providers": formatted_providers}  # Now available in all templates

def get_image_path(base_path, filename_base, default='default_profile.png'):
    for ext in ['.png', '.jpg', '.jpeg']:
        image_path = os.path.join(current_app.root_path, base_path, f"{filename_base}{ext}")
        if os.path.exists(image_path):
            return f"{filename_base}{ext}"
    return default

@blueprint.route('/doctor/<token>')
def doctor_profile(token):
    doctor = Doctors_profiles.query.filter_by(token=token).first_or_404()

    profile_image = get_image_path(
        'static/assets_jaikalki/assets_minaai/images/uploads/',
        f"doctor_{doctor.id}"
    )

    og_image = get_image_path(
        'static/assets_jaikalki/assets_minaai/images/uploads/og_images',
        f"meta_{doctor.id}"
    )

    metadata = DoctorMetadata.query.filter_by(doctor_id=doctor.id).first() or {
        "main_title": (
            "Meet Our Doctors - Minaai Hospital | Best Multispecialty Hospital in Bhayandar"
        ),
        "meta_description": (
            "Meet the experienced and highly qualified doctors at Minaai Hospital "
            "who provide exceptional patient care."
        ),
        "meta_keywords": (
            "Experienced doctors, best hospital in Bhayandar, specialist doctors, "
            "top healthcare professionals"
        ),
        "og_title": "Meet Our Doctors | Expert Healthcare Professionals at Minaai Hospital",
        "og_description": (
            "Learn about our dedicated team of doctors who specialize in various "
            "medical fields at Minaai Hospital."
        ),
        "og_image": url_for('static', filename='img/default_og_image.png', _external=True),
        "twitter_title": "Medical Departments at Minaai Hospital | Expert Healthcare Services",
        "twitter_description": (
            "Explore specialized medical departments at Minaai Hospital, including "
            "cardiology, orthopedics, gynecology, and more."
        ),
        "canonical_url": "https://minaaihospital.com/doctors_list"
    }

    return render_template(
        '/minaai/doctor_profile.html',
        doctor=doctor,
        profile_image=profile_image,
        metadata=metadata,
        og_image=og_image
    )


@blueprint.route('/department-list', methods=['GET'])
def department_list():
    departments = db.session.query(
        Department.id,
        Department.category,
        Department.description,
        Department.token
    ).all()

    department_data = []
    for department in departments:
        doctors = db.session.query(
            Doctors_profiles.id,
            Doctors_profiles.name,
            Doctors_profiles.speciality,
            Doctors_profiles.token
        ).filter_by(department_id=department.id).all()

        department_data.append({
            'id': department.id,
            'category': department.category,
            'description': department.description or 'N/A',
            'token': department.token,
            'profile_image': f"assets_jaikalki/assets_minaai/images/uploads/department_{department.id}.jpg",  # ✅ Department image
            'doctors': [{
                'id': doctor.id,
                'name': doctor.name,
                'speciality': doctor.speciality,
                'token': doctor.token,
                'profile_image': f"assets_jaikalki/assets_minaai/images/uploads/doctor_{doctor.id}.png"  # ✅ Doctor profile image
            } for doctor in doctors]
        })

    return render_template('/minaai/department_list.html', departments=department_data)

@blueprint.route('/department/<token>')
def department_profile(token):
    department = Department.query.filter_by(token=token).first_or_404()
    profile_image = f"department_{department.id}.jpg"
    return render_template('/minaai/department_profile.html', department=department , profile_image=profile_image)

@blueprint.route('/doctors_list_department', methods=['GET'])
def get_departments_with_doctors():
    result = []
    departments = db.session.query(Department).all()

    for department in departments:
        doctors = db.session.query(Doctors_profiles).filter_by(department_id=department.id).all()

        result.append({
            "department_id": department.id,
            "department_name": department.category,
            "doctors": [
                {
                    "id": doctor.id,
                    "name": doctor.name,
                    "email": doctor.email,
                    "degree": doctor.degree,
                    "speciality": doctor.speciality,
                    "experience": doctor.experience,
                    "description": doctor.description,
                    "user_id": doctor.user_id,
                    "token": doctor.token
                }
                for doctor in doctors
            ]
        })

    return render_template('/minaai/department_list.html', departments=result)

@blueprint.route('/sitemap.xml')
def sitemap():
    return send_from_directory('static', 'assets_jaikalki/assets_minaai/sitemap.xml')

# @blueprint.route('/blogs', methods=['GET'])
# def show_blogs():
#     blogs = Blog.query.all()  # Fetch all blog entries
#     return render_template('minaai/blogsB.html', blogs=blogs)
#
#
# @blueprint.route('/blog/<string:slug>')
# def blog_detail(slug):
#     blog = Blog.query.filter_by(slug=slug).first_or_404()
#     return render_template('minaai/blog_detailB.html', blog=blog)


@blueprint.route('/')
def index():
    latest_blogs = Blog.query.order_by(Blog.id.desc()).limit(3).all()
    return render_template('minaai/index.html', blogs=latest_blogs)


# blog router

@blueprint.route('/blogs')
def show_blogs():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/blogs.html', blogs=blogs)

@blueprint.route('/world-malaria-day')
def world():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/world-malaria-day.html', blogs=blogs)

@blueprint.route('/emergency-medicine-centre-minaai-hospital')
def blog2():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/emergency-medicine-centre-minaai-hospital.html', blogs=blogs)

@blueprint.route('/intensive-care-unit-icu-meaning-types-facilities')
def blog3():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/intensive-care-unit-icu-meaning-types-facilities.html', blogs=blogs)

@blueprint.route('/cardiology-services-minaai-hospital')
def blog4():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/cardiology-services-minaai-hospital.html', blogs=blogs)

@blueprint.route('/advanced-endoscopy-centre-minaai-hospital')
def blog5():
    return render_template('minaai/blog/advanced-endoscopy-centre.html')

@blueprint.route('/advanced-urology-centre-minaai-hospital')
def blog6():
    return render_template('minaai/blog/advanced-urology-centre.html')

@blueprint.route('/advanced-cancer-care-closer-to-home')
def blog7():
    return render_template('minaai/blog/advanced-cancer-care-closer-to-home.html')


@blueprint.route('/advanced-cancer-surgery-chemotherapy-mira-bhayandar')
def blog8():
    return render_template('minaai/blog/advanced-cancer-surgery-chemotherapy-blog.html')


@blueprint.route('/benefits-of-24-hour-diagnostic-centre')
def blog10():
    return render_template('minaai/blog/benefits-of-24-hour-diagnostic-centre.html')


@blueprint.route('/painless-delivery')
def blog11():
    return render_template('minaai/blog/painless-delivery.html')

@blueprint.route('/hospital-in-house-pharmacy-benefits')
def blog12():
    return render_template('minaai/blog/hospital-in-house-pharmacy-benefits.html')

@blueprint.route('/cardiology-clinic-heart-specialist-mira-bhayandar')
def blog13():
    return render_template('minaai/blog/cardiology-clinic-heart-specialist-mira-bhayandar.html')

@blueprint.route('/comprehensive-diabetes-care-mira-road')
def blog14():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/comprehensive-diabetes-care-mira-road.html', blogs=blogs)


@blueprint.route('/diabetes-symptoms-causes-treatment')
def blog15():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/diabetes-symptoms-causes-treatment.html', blogs=blogs)

@blueprint.route('/symptoms-of-diabetes')
def blog16():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/symptoms-of-diabetes.html', blogs=blogs)

@blueprint.route('/how-to-prevent-diabetes-healthy-lifestyle-tips')
def blog17():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/how-to-prevent-diabetes-healthy-lifestyle-tips.html', blogs=blogs)

@blueprint.route('/Cardiology-blog')
def blog18():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/blog/cardiology-blog.html', blogs=blogs)














# end




@blueprint.route('/testimonials')
def testimonials():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/testimonials.html', blogs=blogs)


# serives

@blueprint.route('/emergency-medicine-centre')
def medicine():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/emergency-medicine-centre.html', blogs=blogs)


@blueprint.route('/intensive-care-unit')
def unit():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/intensive-care-unit.html', blogs=blogs)

@blueprint.route('/cardiology-clinic-heart-specialist')
def specialist():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/cardiology-clinic-heart-specialist.html', blogs=blogs)


@blueprint.route('/state-of-the-art-surgical-orthopedic-centre')
def surgical():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/state-of-the-art-surgical-orthopedic-centre.html', blogs=blogs)


@blueprint.route('/advanced-endoscopy-centre')
def endoscopy():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/advanced-endoscopy-centre.html', blogs=blogs)


@blueprint.route('/advanced-urology-centre')
def urology():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/advanced-urology-centre.html', blogs=blogs)

@blueprint.route('/advanced-laparoscopic-surgery-centre')
def laparoscopic():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/advanced-laparoscopic-surgery-centre.html', blogs=blogs)


@blueprint.route('/advanced-cancer-surgery-chemotherapy-centre')
def chemotherapy():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/advanced-cancer-surgery-chemotherapy-centre.html', blogs=blogs)

@blueprint.route('/painless-delivery-family-planning-centre')
def painless():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/painless-delivery-family-planning-centre.html', blogs=blogs)

@blueprint.route('/neonatal-intensive-care-unit')
def neonatal():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/neonatal-intensive-care-unit.html', blogs=blogs)

@blueprint.route('/super-specialist-opd-mumbai')
def super():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/super-specialist-opd-mumbai.html', blogs=blogs)

@blueprint.route('/24-hour-diagnostic-centre')
def diagnostic():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/24-hour-diagnostic-centre.html', blogs=blogs)

@blueprint.route('/hospital-in-house-pharmacy')
def pharmacy():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/hospital-in-house-pharmacy.html', blogs=blogs)

@blueprint.route('/diabetes-treatment-mira-road')
def diabetes():
    blogs = Blog.query.all()  # Fetch all blog entries
    return render_template('minaai/services/diabetes-treatment-mira-road.html', blogs=blogs)









# end


# doctors profile



@blueprint.route('/dr-dinesh-gangwani')
def profile1():
    return render_template('minaai/doctors-user/dr-dinesh-gangwani.html')

@blueprint.route('/dr-chandrashekar-yadav')
def profile2():
    return render_template('minaai/doctors-user/dr-chandrashekar-yadav.html')

@blueprint.route('/dr-prashant-patil')
def profile3():
    return render_template('minaai/doctors-user/dr-prashant-patil.html')

@blueprint.route('/dr-tejas-deshpande')
def profile4():
    return render_template('minaai/doctors-user/dr-tejas-deshpande.html')

@blueprint.route('/dr-dyneshwar-halnor')
def profile5():
    return render_template('minaai/doctors-user/dr-dyneshwar-halnor.html')

@blueprint.route('/dr-amit-maurya')
def profile6():
    return render_template('minaai/doctors-user/dr-amit-maurya.html')

@blueprint.route('/dr-priyam-mishra')
def profile7():
    return render_template('minaai/doctors-user/dr-priyam-mishra.html')

@blueprint.route('/dr-manomita-devsingh')
def profile8():
    return render_template('minaai/doctors-user/dr-manomita-devsingh.html')

@blueprint.route('/dr-rohit-singh')
def profile9():
    return render_template('minaai/doctors-user/dr-rohit-singh.html')

@blueprint.route('/dr-aditya-manke')
def profile10():
    return render_template('minaai/doctors-user/dr-aditya-manke.html')

@blueprint.route('/dr-suman-chaurasia-nag')
def profile11():
    return render_template('minaai/doctors-user/dr-suman-chaurasia-nag.html')

@blueprint.route('/dr-shipra-tyagi')
def profile12():
    return render_template('minaai/doctors-user/dr-shipra-tyagi.html')

@blueprint.route('/dr-dimple-doshi')
def profile13():
    return render_template('minaai/doctors-user/dr-dimple-doshi.html')

@blueprint.route('/dr-ramvilas-nag')
def profile14():
    return render_template('minaai/doctors-user/dr-ramvilas-nag.html')

@blueprint.route('/dr-rahul-singh')
def profile15():
    return render_template('minaai/doctors-user/dr-rahul-singh.html')

@blueprint.route('/dr-abhishek-chaturvedi')
def profile16():
    return render_template('minaai/doctors-user/dr-abhishek-chaturvedi.html')

@blueprint.route('/dr-darshan-bhansali')
def profile17():
    return render_template('minaai/doctors-user/dr-darshan-bhansali.html')

@blueprint.route('/dr-amit-bhat')
def profile18():
    return render_template('minaai/doctors-user/dr-amit-bhat.html')

@blueprint.route('/dr-raajeev-hingorani')
def profile19():
    return render_template('minaai/doctors-user/dr-raajeev-hingorani.html')





# end