
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# Database

db = SQLAlchemy()


# User Authentication

login_manager = LoginManager()

login_manager.login_view = "login"

login_manager.login_message = (
    "Please log in to access your dashboard."
)

login_manager.login_message_category = "warning"

login_manager.session_protection = "strong"


# Password Security

bcrypt = Bcrypt()


# CSRF Protection

csrf = CSRFProtect()


# Email Service

mail = Mail()


# Rate Limiting

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)
