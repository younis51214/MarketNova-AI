
# ==============================================
# MARKETNOVA AI
# PROFESSIONAL DATABASE MODELS
# Intelligence Beyond Data
# ==============================================

from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import secrets

from flask import current_app
from flask_login import UserMixin

from extensions import db, bcrypt


# ==============================================
# COMMON HELPER FUNCTIONS
# ==============================================

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def generate_token():
    return secrets.token_urlsafe(32)


def hash_token(token):
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def hash_otp(code, salt):
    secret = current_app.config["SECRET_KEY"]

    return hmac.new(
        secret.encode("utf-8"),
        f"{salt}:{code}".encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


# ==============================================
# 1. USER DATABASE MODEL
# ==============================================

class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    first_name = db.Column(
        db.String(80),
        nullable=False
    )

    middle_name = db.Column(
        db.String(80),
        nullable=True
    )

    last_name = db.Column(
        db.String(80),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False,
        index=True
    )

    phone_number = db.Column(
        db.String(30),
        nullable=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    company_name = db.Column(
        db.String(150),
        nullable=True
    )

    business_type = db.Column(
        db.String(100),
        nullable=True
    )

    country = db.Column(
        db.String(100),
        nullable=True
    )

    profile_picture = db.Column(
        db.String(255),
        nullable=True
    )

    role = db.Column(
        db.String(20),
        default="user",
        nullable=False
    )

    subscription_plan = db.Column(
        db.String(20),
        default="free",
        nullable=False
    )

    email_verified = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    account_status = db.Column(
        db.String(20),
        default="active",
        nullable=False
    )

    failed_login_attempts = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    locked_until = db.Column(
        db.DateTime,
        nullable=True
    )

    terms_accepted = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    last_login = db.Column(
        db.DateTime,
        nullable=True
    )

    # DATABASE RELATIONSHIPS

    otp_records = db.relationship(
        "OTPVerification",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    password_resets = db.relationship(
        "PasswordReset",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    login_history = db.relationship(
        "LoginActivity",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    subscriptions = db.relationship(
        "Subscription",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    settings = db.relationship(
        "UserSettings",
        backref="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # FULL NAME

    @property
    def full_name(self):

        return " ".join(
            name for name in [
                self.first_name,
                self.middle_name,
                self.last_name
            ] if name
        )

    # ACCOUNT STATUS

    @property
    def is_active(self):

        return self.account_status == "active"

    @property
    def is_admin(self):

        return self.role == "admin"

    # PASSWORD HASHING

    def set_password(self, password):

        if len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Password exceeds the bcrypt byte limit."
            )

        self.password_hash = (
            bcrypt.generate_password_hash(password)
            .decode("utf-8")
        )

    # PASSWORD VERIFICATION

    def check_password(self, password):

        if len(password.encode("utf-8")) > 72:
            return False

        return bcrypt.check_password_hash(
            self.password_hash,
            password
        )

    # ACCOUNT LOCK CHECK

    def is_locked(self):

        return (
            self.locked_until is not None
            and self.locked_until > utc_now()
        )

    # FAILED LOGIN ATTEMPTS

    def register_failed_login(self):

        if self.locked_until and not self.is_locked():
            self.failed_login_attempts = 0
            self.locked_until = None

        self.failed_login_attempts = (
            self.failed_login_attempts or 0
        ) + 1

        if self.failed_login_attempts >= 5:

            self.locked_until = (
                utc_now() + timedelta(minutes=15)
            )

    # SUCCESSFUL LOGIN

    def register_successful_login(self):

        self.failed_login_attempts = 0
        self.locked_until = None
        self.last_login = utc_now()

    def __repr__(self):

        return f"<User {self.id}>"


    # Password-bound authentication identity

    def get_id(self):

        import hashlib
        import hmac

        from flask import current_app

        secret = current_app.config["SECRET_KEY"]

        if isinstance(secret, str):

            secret = secret.encode("utf-8")

        identity = (
            f"marketnova-session:"
            f"{self.id}:{self.password_hash}"
        ).encode("utf-8")

        signature = hmac.new(

            secret,

            identity,

            hashlib.sha256

        ).hexdigest()

        return f"{self.id}:{signature}"



# ==============================================
# 2. OTP VERIFICATION MODEL
# ==============================================

class OTPVerification(db.Model):

    __tablename__ = "otp_verifications"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    otp_hash = db.Column(
        db.String(255),
        nullable=False
    )

    otp_salt = db.Column(
        db.String(64),
        nullable=False
    )

    purpose = db.Column(
        db.String(50),
        default="email_verification",
        nullable=False
    )

    delivery_method = db.Column(
        db.String(20),
        default="email",
        nullable=False
    )

    attempts = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    max_attempts = db.Column(
        db.Integer,
        default=5,
        nullable=False
    )

    is_used = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    verified_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # GENERATE SIX-DIGIT OTP

    @staticmethod
    def generate_otp():

        return f"{secrets.randbelow(1000000):06d}"

    # STORE PROTECTED OTP

    def set_otp(self, otp):

        self.otp_salt = secrets.token_hex(16)

        self.otp_hash = hash_otp(
            otp,
            self.otp_salt
        )

        self.attempts = 0
        self.is_used = False

        self.max_attempts = current_app.config.get(
            "OTP_MAX_ATTEMPTS", 5
        )

        expiry = current_app.config.get(
            "OTP_EXPIRY_MINUTES", 5
        )

        self.expires_at = (
            utc_now() + timedelta(minutes=expiry)
        )

    # CHECK OTP EXPIRY

    def is_expired(self):

        return utc_now() >= self.expires_at

    # VERIFY OTP

    def verify_otp(self, otp):

        if self.is_used or self.is_expired():
            return False

        if self.attempts >= self.max_attempts:
            return False

        self.attempts += 1

        submitted_hash = hash_otp(
            otp,
            self.otp_salt
        )

        if hmac.compare_digest(
            self.otp_hash,
            submitted_hash
        ):

            self.is_used = True
            self.verified_at = utc_now()

            return True

        return False

    def __repr__(self):

        return f"<OTPVerification {self.id}>"


# ==============================================
# 3. PASSWORD RESET MODEL
# ==============================================

class PasswordReset(db.Model):

    __tablename__ = "password_resets"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    token_hash = db.Column(
        db.String(255),
        unique=True,
        nullable=False,
        index=True
    )

    is_used = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    used_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # GENERATE SECURE RESET TOKEN

    def create_reset_token(self):

        token = generate_token()

        self.token_hash = hash_token(token)

        self.expires_at = (
            utc_now() + timedelta(minutes=15)
        )

        self.is_used = False

        return token

    # VALIDATE RESET TOKEN

    def verify_token(self, token):

        if self.is_used:
            return False

        if utc_now() >= self.expires_at:
            return False

        return hmac.compare_digest(
            self.token_hash,
            hash_token(token)
        )

    # INVALIDATE USED TOKEN

    def mark_as_used(self):

        self.is_used = True
        self.used_at = utc_now()

    def __repr__(self):

        return f"<PasswordReset {self.id}>"


# ==============================================
# 4. LOGIN ACTIVITY MODEL
# ==============================================

class LoginActivity(db.Model):

    __tablename__ = "login_activities"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True
    )

    user_agent = db.Column(
        db.String(500),
        nullable=True
    )

    device_type = db.Column(
        db.String(100),
        nullable=True
    )

    browser = db.Column(
        db.String(100),
        nullable=True
    )

    operating_system = db.Column(
        db.String(100),
        nullable=True
    )

    login_status = db.Column(
        db.String(30),
        nullable=False
    )

    failure_reason = db.Column(
        db.String(255),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    def __repr__(self):

        return f"<LoginActivity {self.id}>"


# ==============================================
# 5. SUBSCRIPTION MODEL
# ==============================================

class Subscription(db.Model):

    __tablename__ = "subscriptions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    plan_name = db.Column(
        db.String(30),
        default="free",
        nullable=False
    )

    billing_cycle = db.Column(
        db.String(20),
        default="monthly",
        nullable=False
    )

    price = db.Column(
        db.Numeric(10, 2),
        default=0,
        nullable=False
    )

    currency = db.Column(
        db.String(10),
        default="USD",
        nullable=False
    )

    payment_status = db.Column(
        db.String(30),
        default="not_required",
        nullable=False
    )

    subscription_status = db.Column(
        db.String(30),
        default="active",
        nullable=False
    )

    auto_renew = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    start_date = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    end_date = db.Column(
        db.DateTime,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    # CHECK SUBSCRIPTION STATUS

    def is_valid(self):

        if self.subscription_status != "active":
            return False

        if self.plan_name == "free":
            return True

        if self.payment_status != "paid":
            return False

        if self.end_date is None:
            return False

        return self.end_date > utc_now()

    def __repr__(self):

        return f"<Subscription {self.id}>"


# ==============================================
# 6. USER SETTINGS MODEL
# ==============================================

class UserSettings(db.Model):

    __tablename__ = "user_settings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    theme = db.Column(
        db.String(20),
        default="dark",
        nullable=False
    )

    language = db.Column(
        db.String(20),
        default="en",
        nullable=False
    )

    currency = db.Column(
        db.String(10),
        default="USD",
        nullable=False
    )

    timezone = db.Column(
        db.String(100),
        default="UTC",
        nullable=False
    )

    email_notifications = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    marketing_notifications = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    security_notifications = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    weekly_reports = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    def __repr__(self):

        return f"<UserSettings {self.id}>"


# ==============================================
# END OF MARKETNOVA AI DATABASE MODELS
# ==============================================
