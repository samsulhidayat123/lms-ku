import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'kunci_rahasia_default')

    database_url = os.getenv('DATABASE_URL')
    if database_url and database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///lms.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Silakan login terlebih dahulu.'
    login_manager.login_message_category = 'danger'

    from app.auth.routes  import auth_bp
    from app.guru.routes  import guru_bp
    from app.siswa.routes import siswa_bp
    from app.admin.routes import admin_bp
    from app.notif.routes import notif_bp

    app.register_blueprint(auth_bp,  url_prefix='/auth')
    app.register_blueprint(guru_bp,  url_prefix='/guru')
    app.register_blueprint(siswa_bp, url_prefix='/siswa')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(notif_bp, url_prefix='/notif')

    from app import models  # noqa: F401

    return app