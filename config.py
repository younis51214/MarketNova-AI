
import os
from datetime import timedelta
from dotenv import load_dotenv


# Load environment variables

load_dotenv()


def env_bool(name, default=False):
    value = os.getenv(name, str(default))
    return value.strip().lower() in (
        "true", "1", "yes", "on"
    )


class Config:

    # APPLICATION CONFIGURATION

    APP_NAME = os.getenv(
        "APP_NAME", "MarketNova AI"
    )

    APP_VERSION = os.getenv(
        "APP_VERSION", "2.0.0"
    )

    APP_ENV = os.getenv(
        "APP_ENV", "development"
    )

    APP_HOST = os.getenv(
        "APP_HOST", "127.0.0.1"
    )

    APP_PORT = int(
        os.getenv("APP_PORT", "8501")
    )

    DEBUG = env_bool("FLASK_DEBUG", False)

    # SECURITY CONFIGURATION

    SECRET_KEY = os.getenv("SECRET_KEY")

    # DATABASE CONFIGURATION

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///marketnova.db"
    )

    # MARKETNOVA_POSTGRESQL_V1
    if SQLALCHEMY_DATABASE_URI.startswith(("postgresql://", "postgres://")):
        SQLALCHEMY_DATABASE_URI = (
            "postgresql+psycopg://"
            + SQLALCHEMY_DATABASE_URI.split("://", 1)[1]
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True
    }

    # SESSION SECURITY

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SECURE = env_bool(
        "SESSION_COOKIE_SECURE", False
    )

    SESSION_COOKIE_SAMESITE = "Lax"

    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(
            os.getenv(
                "SESSION_LIFETIME_MINUTES", "60"
            )
        )
    )

    # REMEMBER ME SECURITY

    REMEMBER_COOKIE_HTTPONLY = True

    REMEMBER_COOKIE_SECURE = (
        SESSION_COOKIE_SECURE
    )

    REMEMBER_COOKIE_SAMESITE = "Lax"

    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    # CSRF PROTECTION

    WTF_CSRF_ENABLED = True

    WTF_CSRF_TIME_LIMIT = 3600

    # PASSWORD HASHING

    BCRYPT_LOG_ROUNDS = 12

    # EMAIL CONFIGURATION

    MAIL_SERVER = os.getenv(
        "MAIL_SERVER", "smtp.gmail.com"
    )

    MAIL_PORT = int(
        os.getenv("MAIL_PORT", "587")
    )

    MAIL_USE_TLS = env_bool(
        "MAIL_USE_TLS", True
    )

    MAIL_USE_SSL = False

    MAIL_USERNAME = os.getenv("MAIL_USERNAME")

    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")

    MAIL_DEFAULT_SENDER = os.getenv(
        "MAIL_DEFAULT_SENDER"
    )

    # OTP CONFIGURATION

    OTP_EXPIRY_MINUTES = int(
        os.getenv("OTP_EXPIRY_MINUTES", "5")
    )

    OTP_MAX_ATTEMPTS = int(
        os.getenv("OTP_MAX_ATTEMPTS", "5")
    )

    # FILE UPLOAD LIMIT

    MAX_CONTENT_LENGTH = (
        int(os.getenv("MAX_UPLOAD_MB", "16"))
        * 1024 * 1024
    )

    # RATE LIMITING

    RATELIMIT_STORAGE_URI = os.getenv(
        "RATELIMIT_STORAGE_URI", "memory://"
    )

    if os.getenv("VERCEL") == "1":
        if not RATELIMIT_STORAGE_URI.startswith(("redis://", "rediss://")):
            raise RuntimeError("Shared Redis rate limiting is required.")


    RATELIMIT_HEADERS_ENABLED = True


    # ==========================================
    # PAYMENT SECURITY CONFIGURATION
    # ==========================================

    PAYMENT_TEST_MODE = (

        # MARKETNOVA_CLOUD_DEMO_V1
        APP_ENV in ("development", "university_demo")

        and __import__("os").getenv(
            "PAYMENT_TEST_MODE",
            "false"
        ).strip().lower() == "true"

    )

