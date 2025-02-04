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
#from apps.common.util import generate_math_problem
db = SQLAlchemy()
login_manager = LoginManager()


def register_extensions(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
    login_manager.init_app(app)


def register_blueprints(app):
    for module_name in ('authentication', 'home', 'admin'):
        module = import_module('apps.{}.routes'.format(module_name))
        app.register_blueprint(module.blueprint)


def configure_database(app):

    @app.before_first_request
    def initialize_database():
        try:
            with app.app_context():
                db.create_all()
            #db.create_all()

        except Exception as e:

            print('> Error: DBMS Exception: ' + str(e) )

            # fallback to SQLite
            basedir = os.path.abspath(os.path.dirname(__file__))
            app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'db.sqlite3')

            print('> Fallback to SQLite ')
            db.create_all()


    @app.teardown_request
    def shutdown_session(exception=None):
        db.session.remove()

from apps.authentication.oauth import github_blueprint

def create_app(config):
    app = Flask(__name__)

    app.config.from_object(config)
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
