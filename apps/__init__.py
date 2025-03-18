# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
import os

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from importlib import import_module
from flask_cors import CORS, cross_origin
from flask_mail import Mail
#from apps.common.util import generate_math_problem
db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()


def register_extensions(app):
    db.init_app(app)
    #with app.app_context():
        #db.create_all()
    login_manager.init_app(app)


def register_blueprints(app):
    for module_name in ('authentication', 'home', 'admin'):
        module = import_module('apps.{}.routes'.format(module_name))
        app.register_blueprint(module.blueprint)


from flask import request

def configure_database(app):
    @app.before_request
    def before_request():
        if request.path.startswith('/static/') or request.path.endswith('.ico'):
            return  # Skip static files and favicon requests

        # Your actual logic here (e.g., database setup, authentication)
        pass  # Placeholder to indicate no action for now



    @app.teardown_request
    def shutdown_session(exception=None):
        db.session.remove()

from apps.authentication.oauth import github_blueprint

def create_app(config):
    app = Flask(__name__)

    app.config.from_object(config)
    mail.init_app(app)
    register_extensions(app)
    CORS(app, resources={
        r"/api/*": {
            "origins": [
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
        }
    })

    app.register_blueprint(github_blueprint, url_prefix="/login")

    register_blueprints(app)
    configure_database(app)
    #db.init_app(app)

    return app