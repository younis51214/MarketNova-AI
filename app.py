# ==============================================
# MARKETNOVA AI
# MAIN APPLICATION BACKEND
# Intelligence Beyond Data
# ==============================================

import os
from datetime import datetime, timezone
from math import ceil

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    flash,
    session,
    make_response,
    render_template,
    jsonify,
    send_file
)

from flask_login import (
    login_required,
    current_user,
    logout_user,
    login_user
)

from flask_compress import Compress

from email_validator import (
    validate_email,
    EmailNotValidError
)

from sqlalchemy.exc import IntegrityError

from profile_service import (
    get_user_profile,
    update_user_profile,
    get_recent_login_activity,
    get_user_initials
)

from password_pin_recovery import (
    request_pin,
    verify_pin,
    valid_grant,
    finish_reset,
    GENERIC_MESSAGE
)

from forms import LoginForm, RegistrationForm

from login_service import (
    authenticate_user,
    complete_login
)

from captcha_service import (
    create_captcha,
    verify_captcha
)

from otp_service import (
    create_and_send_otp,
    verify_user_otp
)

from config import Config

from extensions import (
    db,
    bcrypt,
    login_manager,
    csrf,
    mail,
    limiter
)

from models import (
    User,
    OTPVerification,
    PasswordReset,
    LoginActivity,
    Subscription,
    UserSettings
)


# ==============================================
# APPLICATION FACTORY
# ==============================================

def create_app():

    # MARKETNOVA_VERCEL_INSTANCE_V1
    if __import__("os").getenv("VERCEL") == "1":
        app = Flask(
            __name__,
            instance_path="/tmp/marketnova_instance"
        )
    else:
        app = Flask(__name__)

    @app.route("/favicon.ico")
    def marketnova_favicon():
        return redirect(
            url_for("static", filename="images/favicon.svg")
        )


    # GLOBAL HTTP-COMPATIBLE SECURITY HEADERS

    @app.after_request
    def apply_global_security_headers(response):

        if request.endpoint in ("login", "register", "captcha_image"):
            response.headers["Cache-Control"] = "no-store, private, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"


        response.headers.setdefault(
            "X-Content-Type-Options", "nosniff"
        )

        response.headers.setdefault(
            "X-Frame-Options", "DENY"
        )

        response.headers.setdefault(
            "Referrer-Policy",
            "strict-origin-when-cross-origin"
        )

        return response

    # LOAD APPLICATION CONFIGURATION

    app.config.from_object(Config)

    # VERIFY SECRET KEY

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is missing from the .env file."
        )

    if app.config["SECRET_KEY"] == (
        "PASTE_YOUR_GENERATED_SECRET_KEY_HERE"
    ):
        raise RuntimeError(
            "Please configure a real secret key."
        )

    # CREATE INSTANCE DIRECTORY

    os.makedirs(
        app.instance_path,
        exist_ok=True
    )

    # ==========================================
    # PUBLIC STATIC ASSET COMPRESSION
    # ==========================================

    app.config["COMPRESS_REGISTER"] = False
    app.config["COMPRESS_ALGORITHM"] = ["gzip"]
    app.config["COMPRESS_ALGORITHM_STREAMING"] = ["gzip"]
    app.config["COMPRESS_LEVEL"] = 6
    app.config["COMPRESS_MIN_SIZE"] = 1024

    app.config["COMPRESS_MIMETYPES"] = [
        "text/css",
        "text/javascript",
        "application/javascript"
    ]

    static_compressor = Compress(app)

    @app.after_request
    def compress_public_assets(response):

        if (
            request.endpoint == "static"
            and request.method == "GET"
            and request.path.lower().endswith(
                (".js", ".css")
            )
            and response.status_code == 200
            and not response.cache_control.private
            and not response.cache_control.no_store
            and not response.cache_control.no_transform
            and not response.headers.get("Content-Encoding")
            and not request.headers.get("Range")
        ):
            response.vary.add("Accept-Encoding")
            return static_compressor.after_request(response)

        return response

    # ==========================================
    # INITIALIZE BACKEND EXTENSIONS
    # ==========================================

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)

    # ==========================================
    # USER SESSION LOADER
    # ==========================================

    @login_manager.user_loader
    def load_user(session_identity):

        import hmac

        try:

            user_id, signature = (
                session_identity.split(":", 1)
            )

            if not user_id.isdigit():
                return None

            if len(signature) != 64:
                return None

            user = db.session.get(
                User,
                int(user_id)
            )

            if (
                user is None
                or not user.is_active
                or not user.email_verified
            ):
                return None

            if not hmac.compare_digest(
                user.get_id(),
                session_identity
            ):
                return None

            return user

        except (
            ValueError,
            TypeError,
            AttributeError,
            OverflowError
        ):
            return None

    # ==========================================
    # PUBLIC WEBSITE ROUTES
    # ==========================================

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/features")
    def features():
        return render_template("features.html")

    @app.route("/solutions")
    def solutions():
        return render_template("solutions.html")

    @app.route("/pricing")
    def pricing():
        return render_template("pricing.html")

    @app.route("/resources")
    def resources():
        return render_template("resources.html")

    @app.route("/contact")
    def contact():
        return render_template("contact.html")

    # ==========================================
    # AUTHENTICATION ROUTES
    # ==========================================

    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def login():

        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        form = LoginForm()

        if request.method == "POST":

            # MANDATORY CAPTCHA VERIFICATION

            captcha_valid, captcha_message = verify_captcha(
                request.form.get("captcha", "")
            )

            if not captcha_valid:

                flash(captcha_message, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 400

            # VALIDATE LOGIN FORM

            if not form.validate_on_submit():

                for errors in form.errors.values():
                    for error in errors:
                        flash(error, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 400

            # AUTHENTICATE USER

            success, user, message = authenticate_user(
                form.email.data,
                form.password.data
            )

            if not success:

                # RECOVER UNVERIFIED ACCOUNTS
                # ONLY AFTER CORRECT PASSWORD

                if (
                    user is not None
                    and not user.email_verified
                    and user.is_active
                ):

                    session.clear()

                    session["pending_user_id"] = user.id

                    sent, otp_message = create_and_send_otp(
                        user.id
                    )

                    flash(
                        otp_message,
                        "success" if sent else "error"
                    )

                    return redirect(
                        url_for("verify_email")
                    )

                flash(message, "error")

                return render_template(
                    "login.html",
                    form=form
                ), 401

            # RECORD SUCCESSFUL LOGIN

            if not complete_login(user):

                flash(
                    "Unable to complete login. Please try again.",
                    "error"
                )

                return render_template(
                    "login.html",
                    form=form
                ), 500

            # SUBSCRIPTION LOGIN RESTORATION

            pending_subscription = session.get(
                "pending_subscription"
            )

            session.clear()

            logged_in = login_user(
                user,
                remember=form.remember.data,
                fresh=True
            )

            if not logged_in:

                flash(
                    "Unable to sign in.",
                    "error"
                )

                return redirect(url_for("login"))

            session.permanent = True

            flash(
                "Welcome back, " + user.first_name + "!",
                "success"
            )

            # RESTORE SELECTED SUBSCRIPTION

            if isinstance(pending_subscription, dict):

                from subscription_routes import validate_plan

                selected_plan = pending_subscription.get(
                    "plan", ""
                )

                selected_billing = pending_subscription.get(
                    "billing", ""
                )

                if (
                    isinstance(selected_plan, str)
                    and isinstance(selected_billing, str)
                    and validate_plan(
                        selected_plan,
                        selected_billing
                    )
                ):

                    return redirect(
                        url_for(
                            "subscription.checkout",
                            plan=selected_plan,
                            billing=selected_billing
                        )
                    )

            return redirect(
                url_for("dashboard")
            )

        return render_template(
            "login.html",
            form=form
        )

    # ==========================================
    # REGISTRATION PAGE
    # ==========================================

    @app.route("/register", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def register():

        form = RegistrationForm()

        # MANDATORY CAPTCHA SECURITY

        if request.method == "POST":

            captcha_input = request.form.get(
                "captcha",
                ""
            )

            captcha_valid, captcha_message = verify_captcha(
                captcha_input
            )

            if not captcha_valid:

                flash(
                    captcha_message,
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 400

        if form.validate_on_submit():

            existing_user = User.query.filter_by(
                email=form.email.data
            ).first()

            if existing_user:

                flash(
                    "An account already exists with this email.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 409

            try:

                user = User(
                    first_name=form.first_name.data,
                    middle_name=form.middle_name.data or None,
                    last_name=form.last_name.data,
                    email=form.email.data,
                    phone_number=form.phone_number.data or None,
                    role="user",
                    subscription_plan="free",
                    email_verified=False,
                    account_status="active",
                    terms_accepted=True
                )

                user.set_password(
                    form.password.data
                )

                db.session.add(user)
                db.session.flush()

                subscription = Subscription(
                    user_id=user.id,
                    plan_name="free",
                    billing_cycle="monthly",
                    price=0,
                    currency="USD",
                    payment_status="not_required",
                    subscription_status="active",
                    auto_renew=False
                )

                db.session.add(subscription)

                settings = UserSettings(
                    user_id=user.id,
                    theme="dark",
                    language="en",
                    currency="USD",
                    timezone="UTC",
                    email_notifications=True,
                    marketing_notifications=False,
                    security_notifications=True,
                    weekly_reports=False
                )

                db.session.add(settings)
                db.session.commit()

            except IntegrityError:

                db.session.rollback()

                flash(
                    "Account could not be created. Email may already exist.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 409

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Registration failed."
                )

                flash(
                    "Registration failed. Please try again.",
                    "error"
                )

                return render_template(
                    "register.html",
                    form=form
                ), 500

            flash(
                "Account created successfully!",
                "success"
            )

            session["pending_user_id"] = user.id

            sent, message = create_and_send_otp(user.id)

            flash(
                message,
                "success" if sent else "error"
            )

            return redirect(
                url_for("verify_email")
            )

        if request.method == "POST":

            for errors in form.errors.values():
                for error in errors:
                    flash(error, "error")

            return render_template(
                "register.html",
                form=form
            ), 400

        return render_template(
            "register.html",
            form=form
        )

    # ==========================================
    # DASHBOARD ROUTE
    # ==========================================

    @app.route("/dashboard")
    @login_required
    def dashboard():

        if (
            not current_user.is_active
            or not current_user.email_verified
        ):

            logout_user()
            session.clear()

            session["_remember"] = "clear"

            flash(
                "Please sign in with a verified account.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        return render_template(
            "dashboard.html"
        )

    # ==========================================
    # APPLICATION HEALTH CHECK
    # ==========================================

    @app.route("/health")
    def health():

        return jsonify({
            "status": "online",
            "application": app.config["APP_NAME"],
            "version": app.config["APP_VERSION"],
            "environment": app.config["APP_ENV"]
        }), 200

    # ==========================================
    # ERROR HANDLERS
    # ==========================================

    @app.errorhandler(404)
    def page_not_found(error):

        return """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>404 | MarketNova AI</title>
        </head>
        <body style="
            background:#081120;
            color:#ffffff;
            font-family:Arial,sans-serif;
            text-align:center;
            padding:100px 20px;
        ">
            <h1 style="color:#38bdf8;font-size:80px;">
                404
            </h1>
            <h2>Page Not Found</h2>
            <p>
                The requested page could not be found.
            </p>
            <a href="/" style="color:#38bdf8;">
                Return to MarketNova AI
            </a>
        </body>
        </html>
        """, 404

    @app.errorhandler(413)
    def file_too_large(error):

        return jsonify({
            "status": "error",
            "message": "Uploaded file exceeds the allowed size."
        }), 413

    @app.errorhandler(429)
    def too_many_requests(error):

        return jsonify({
            "status": "error",
            "message": "Too many requests. Please try again later."
        }), 429

    @app.errorhandler(500)
    def internal_server_error(error):

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "An internal server error occurred."
        }), 500

    # ==========================================
    # EMAIL OTP VERIFICATION
    # ==========================================

    @app.route("/verify-email", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def verify_email():

        user_id = session.get("pending_user_id")

        if not user_id:
            return redirect(url_for("register"))

        user = db.session.get(User, user_id)

        if not user or not user.is_active:

            session.pop("pending_user_id", None)

            return redirect(url_for("register"))

        if user.email_verified:

            session.pop("pending_user_id", None)

            return redirect(url_for("login"))

        if request.method == "POST":

            otp = request.form.get("otp", "").strip()

            success, message = verify_user_otp(
                user.id,
                otp
            )

            if success:

                session.pop("pending_user_id", None)

                flash(message, "success")

                return redirect(url_for("login"))

            flash(message, "error")

            return redirect(url_for("verify_email"))

        # MASK REGISTERED EMAIL

        local, domain = user.email.rsplit("@", 1)

        masked_email = local[:1] + "***@" + domain

        # GET LATEST OTP RECORD

        record = OTPVerification.query.filter_by(
            user_id=user.id,
            purpose="email_verification"
        ).order_by(
            OTPVerification.id.desc()
        ).first()

        otp_remaining = 0
        resend_remaining = 0

        if record:

            now = datetime.now(
                timezone.utc
            ).replace(tzinfo=None)

            if (
                not record.is_used
                and record.attempts < record.max_attempts
            ):

                otp_remaining = max(
                    0,
                    ceil(
                        (record.expires_at - now)
                        .total_seconds()
                    )
                )

            resend_remaining = max(
                0,
                ceil(
                    60 - (
                        now - record.created_at
                    ).total_seconds()
                )
            )

        return render_template(
            "verify_email.html",
            masked_email=masked_email,
            otp_remaining=otp_remaining,
            resend_remaining=resend_remaining
        )

    # ==========================================
    # RESEND OTP
    # ==========================================

    @app.route("/resend-otp", methods=["POST"])
    @limiter.limit("5 per hour")
    def resend_otp():

        user_id = session.get("pending_user_id")

        if not user_id:
            return redirect(url_for("register"))

        user = db.session.get(User, user_id)

        if not user or not user.is_active:

            session.pop("pending_user_id", None)

            return redirect(url_for("register"))

        success, message = create_and_send_otp(
            user.id
        )

        flash(
            message,
            "success" if success else "error"
        )

        return redirect(url_for("verify_email"))

    # ==========================================
    # CAPTCHA SECURITY VERIFICATION
    # ==========================================

    @app.route("/captcha-image", methods=["GET"])
    @limiter.limit("30 per minute")
    def captcha_image():

        image = create_captcha()

        response = send_file(
            image,
            mimetype="image/png",
            max_age=0
        )

        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, "
            "max-age=0"
        )

        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        return response


    # ==========================================
    # MARKETNOVA RESET PIN RECOVERY
    # ==========================================

    def recovery_response(value):
        response = make_response(value)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    @app.route("/forgot-password", methods=["GET", "POST"])
    @limiter.limit("5 per hour", methods=["POST"])
    def forgot_password():

        if request.method == "POST":
            import secrets

            if request.form.get("action") == "resend":
                email = session.get("recovery_email", "")
            else:
                email = request.form.get("email", "").strip()

            try:
                email = validate_email(
                    email,
                    check_deliverability=False
                ).normalized.lower()
            except EmailNotValidError:
                flash("Please enter a valid email address.", "error")
                return recovery_response(
                    redirect(url_for("forgot_password"))
                )

            if (
                session.get("recovery_email") != email
                or not session.get("recovery_challenge")
            ):
                session["recovery_challenge"] = secrets.token_urlsafe(32)

            session["recovery_email"] = email
            session.pop("recovery_grant", None)

            request_pin(
                email,
                session["recovery_challenge"]
            )

            flash(GENERIC_MESSAGE, "success")

            return recovery_response(
                redirect(url_for("reset_password"))
            )

        return recovery_response(
            render_template("forgot_password.html")
        )

    @app.route("/reset-password", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def reset_password():

        email = session.get("recovery_email")
        challenge = session.get("recovery_challenge")
        grant = session.get("recovery_grant")

        if not email or not challenge:
            flash("Request a password reset PIN first.", "error")
            return recovery_response(
                redirect(url_for("forgot_password"))
            )

        if request.method == "POST":

            if request.form.get("action") == "verify_pin":

                new_grant = verify_pin(
                    email,
                    challenge,
                    request.form.get("pin", "").strip()
                )

                if new_grant:
                    session["recovery_grant"] = new_grant
                    flash("PIN verified successfully.", "success")
                else:
                    flash(
                        "Invalid or expired PIN. "
                        "Request a new PIN if necessary.",
                        "error"
                    )

                return recovery_response(
                    redirect(url_for("reset_password"))
                )

            if not valid_grant(email, challenge, grant):
                session.pop("recovery_grant", None)
                flash("Please verify a valid reset PIN.", "error")
                return recovery_response(
                    redirect(url_for("reset_password"))
                )

            user_id, message = finish_reset(
                email,
                challenge,
                grant,
                request.form.get("password", ""),
                request.form.get("confirm_password", "")
            )

            if user_id is None:
                flash(message, "error")
                return recovery_response(
                    redirect(url_for("reset_password"))
                )

            # Password is changed and recovery grant consumed.
            user = db.session.get(User, user_id)

            logout_user()
            session.clear()
            session["_remember"] = "clear"

            if (
                user
                and user.is_active
                and user.email_verified
                and complete_login(user)
                and login_user(user, remember=False, fresh=True)
            ):
                session.permanent = True
                flash(
                    "Password reset successfully. Welcome back!",
                    "success"
                )

                return recovery_response(
                    redirect(url_for("dashboard"))
                )

            # Fail closed if secure session creation is unsuccessful.
            flash(
                "Password changed. Please sign in with your new password.",
                "success"
            )
            return recovery_response(
                redirect(url_for("login"))
            )

        if valid_grant(email, challenge, grant):
            return recovery_response(
                render_template(
                    "reset_password.html",
                    token_valid=True
                )
            )

        session.pop("recovery_grant", None)

        return recovery_response(
            render_template("verify_reset_pin.html")
        )

    # ==========================================
    # PRIVATE DASHBOARD PROTECTION
    # ==========================================

    @app.after_request
    def protect_private_dashboard(response):

        if request.endpoint == "dashboard":

            response.headers["Cache-Control"] = (
                "no-store, no-cache, "
                "must-revalidate, private, max-age=0"
            )

            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

            response.headers["X-Content-Type-Options"] = (
                "nosniff"
            )

        return response

    # ==========================================
    # USER PROFILE
    # ==========================================

    @app.route(
        "/profile",
        methods=["GET", "POST"]
    )
    @login_required
    @limiter.limit(
        "10 per minute",
        methods=["POST"]
    )
    def profile():

        # VERIFY ACCOUNT SECURITY

        if (
            not current_user.is_active
            or not current_user.email_verified
        ):

            logout_user()
            session.clear()

            session["_remember"] = "clear"

            flash(
                "Please sign in with a verified account.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        user_id = current_user.id

        # UPDATE PROFILE INFORMATION

        if request.method == "POST":

            success, message = update_user_profile(
                user_id,
                request.form
            )

            flash(
                message,
                "success" if success else "error"
            )

            return redirect(
                url_for("profile")
            )

        # RETRIEVE DATABASE INFORMATION

        profile_data = get_user_profile(
            user_id
        )

        if profile_data is None:

            logout_user()
            session.clear()

            session["_remember"] = "clear"

            flash(
                "Your account is unavailable.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        activities = get_recent_login_activity(
            user_id
        )

        return render_template(
            "profile.html",
            profile=profile_data,
            activities=activities
        )

    # ==========================================
    # SECURE LOGOUT
    # ==========================================

    @app.route(
        "/logout",
        methods=["POST"]
    )
    @login_required
    def logout():

        logout_user()
        session.clear()

        session["_remember"] = "clear"

        flash(
            "You have been logged out successfully.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    # ==========================================
    # DYNAMIC USER TEMPLATE INFORMATION
    # ==========================================

    @app.context_processor
    def inject_user_information():

        if current_user.is_authenticated:

            return {
                "account_name": current_user.full_name,
                "account_email": current_user.email,
                "account_initials": get_user_initials(
                    current_user
                ),
                "account_plan": (
                    current_user.subscription_plan
                    or "free"
                ).title()
            }

        return {
            "account_name": "Guest",
            "account_email": "",
            "account_initials": "G",
            "account_plan": "Free"
        }

    # ==========================================
    # PRIVATE PAGE CACHE PROTECTION
    # ==========================================

    @app.after_request
    def protect_profile_response(response):

        if request.endpoint in {
            "profile",
            "logout"
        }:

            response.headers["Cache-Control"] = (
                "no-store, no-cache, "
                "must-revalidate, private, max-age=0"
            )

            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

            response.headers["X-Content-Type-Options"] = (
                "nosniff"
            )

        return response

    # ==========================================
    # MARKETNOVA DATASET ANALYZER
    # ==========================================

    from dataset_routes import dataset_bp

    app.register_blueprint(dataset_bp)

    # ==========================================
    # MARKETNOVA SUBSCRIPTION SYSTEM
    # ==========================================

    from subscription_routes import subscription_bp

    app.register_blueprint(subscription_bp)

    # ==========================================
    # SECURE PAYMENT SYSTEM
    # ==========================================

    from payment_models import PaymentTransaction
    from payment_routes import payment_bp

    app.register_blueprint(payment_bp)

    # ==========================================
    # PRIVATE PAYMENT HISTORY MODULE
    # ==========================================

    from payment_history_routes import payment_history_bp

    app.register_blueprint(payment_history_bp)

    # ==========================================
    # SECURE INVOICE SYSTEM
    # ==========================================

    from invoice_routes import invoice_bp

    app.register_blueprint(invoice_bp)

    # ==========================================
    # AUTOMATIC DEMO SUBSCRIPTION EXPIRY
    # ==========================================

    from services.subscription_expiry import (
        register_subscription_expiry
    )

    register_subscription_expiry(app)

    # ==========================================
    # SUBSCRIPTION MANAGEMENT SYSTEM
    # ==========================================

    from subscription_management_routes import (
        subscription_management_bp
    )

    app.register_blueprint(subscription_management_bp)

    # ==========================================
    # SUBSCRIPTION ACCESS CONTROL
    # ==========================================

    from access_control import register_access_control

    register_access_control(app)

    @app.get("/access-denied")
    def access_denied_preview():

        from flask import abort

        from access_control import (
            is_verified_account,
            can_access_feature,
            access_denied_response
        )

        from payment_service import is_test_mode_enabled

        if not is_test_mode_enabled():
            abort(404)

        if not is_verified_account():
            abort(403)

        if can_access_feature("automation"):
            return "Your plan already includes this feature."

        return access_denied_response("automation")

    # ==========================================
    # USAGE MONITORING DASHBOARD
    # ==========================================

    from usage_routes import usage_bp

    app.register_blueprint(usage_bp)

    # ==========================================
    # CENTRAL BACKEND ROUTE PROTECTION
    # ==========================================

    from route_protection import register_route_protection

    register_route_protection(app)

    # SECURE OWNER PROFILE CONTEXT

    from owner_access import is_owner_account

    @app.context_processor
    def inject_owner_profile():

        return {
            "is_owner_profile": is_owner_account()
        }

    # ==========================================
    # SECURE PROFILE PICTURE BLUEPRINT
    # ==========================================

    from profile_picture_routes import picture_bp

    app.register_blueprint(picture_bp)

    # ==========================================
    # MARKETNOVA_SUBSCRIPTION_CHANGES_V1
    # ==========================================

    from subscription_change_routes import (
        subscription_change_bp
    )

    app.register_blueprint(subscription_change_bp)

    # ==========================================
    # MARKETNOVA_SUBSCRIPTION_EXECUTOR_V1
    # ==========================================

    from services.subscription_change_executor import (
        process_due_subscription_changes
    )

    @app.before_request
    def execute_scheduled_subscription_changes():

        from flask import request
        from flask_login import current_user

        monitored_routes = {
            "/my-subscription",
            "/api/subscriptions/pending-change",
            "/api/subscriptions/change-history"
        }

        if request.method != "GET":
            return None

        if request.path not in monitored_routes:
            return None

        if not current_user.is_authenticated:
            return None

        process_due_subscription_changes()

        return None

    # ==========================================
    # MARKETNOVA_INTELLIGENCE_API_V1
    # ==========================================

    from intelligence_routes import intelligence_bp

    app.register_blueprint(intelligence_bp)

    # ==========================================
    # MARKETNOVA_ANALYTICS_DASHBOARD_V1
    # ==========================================

    from marketing_analytics_routes import (
        marketing_analytics_bp
    )

    app.register_blueprint(marketing_analytics_bp)

    # ==========================================
    # MARKETNOVA_PREDICTIVE_INTELLIGENCE_V1
    # ==========================================

    from prediction_routes import prediction_bp

    app.register_blueprint(prediction_bp)

    # ==========================================
    # MARKETNOVA_ADVISOR_V1
    # ==========================================

    from advisor_routes import advisor_bp

    app.register_blueprint(advisor_bp)

    # ==========================================
    # MARKETNOVA_INTELLIGENCE_HUB_V1
    # ==========================================

    from intelligence_hub_routes import hub_bp

    app.register_blueprint(hub_bp)

    # ==========================================
    # MARKETNOVA_PLANNING_TOOLS_V1
    # ==========================================

    from planning_routes import planning_bp

    app.register_blueprint(planning_bp)

    # ==========================================
    # MARKETNOVA_MARKET_RESEARCH_V1
    # ==========================================

    from market_research_routes import research_bp

    app.register_blueprint(research_bp)

    # ==========================================
    # MARKETNOVA_STRATEGY_TOOLS_V1
    # ==========================================

    from strategy_routes import strategy_bp

    app.register_blueprint(strategy_bp)

    # ==========================================
    # MARKETNOVA_PRODUCT_STUDIO_V1
    # ==========================================

    from product_studio_routes import product_studio_bp

    app.register_blueprint(product_studio_bp)

    # ==========================================
    # MARKETNOVA_FINAL_TOOLS_V1
    # ==========================================

    from final_tools_routes import final_tools_bp

    app.register_blueprint(final_tools_bp)

    # ==========================================
    # MARKETNOVA_DATASET_CONNECTOR_V1
    # ==========================================

    from dataset_connector_routes import (
        dataset_connector_bp
    )

    app.register_blueprint(dataset_connector_bp)

    # ==========================================
    # MARKETNOVA_ANALYSIS_HISTORY_V1
    # ==========================================

    from analysis_history_routes import history_bp

    app.register_blueprint(history_bp)

    # ==========================================
    # MARKETNOVA_BUSINESS_REGISTRATION_REPAIR
    # ==========================================

    from business_intelligence_routes import business_bp

    app.register_blueprint(business_bp)

    # ==========================================
    # MARKETNOVA_CENTRAL_HISTORY_V1
    # ==========================================

    from flask import request as history_request

    from flask_login import current_user as history_user

    from services.history_integration import (
        HistoryIntegration
    )

    @app.after_request
    def save_central_analysis_history(response):

        if history_request.method != "POST":
            return response

        if response.status_code != 200:
            return response

        if not response.is_json:
            return response

        if not history_user.is_authenticated:
            return response

        feature = HistoryIntegration.resolve_feature(
            history_request.path
        )

        if feature is None:
            return response

        try:

            result = response.get_json(silent=True)

            if not isinstance(result, dict):
                return response

            if result.get("success") is not True:
                return response

            if "history" in result:
                return response

            updated = HistoryIntegration.process_result(
                feature,
                result
            )

            response.set_data(
                app.json.dumps(updated)
            )

            response.headers["Cache-Control"] = (
                "no-store, private"
            )

        except Exception:

            app.logger.warning(
                "Central history integration failed."
            )

        return response

    # ==========================================
    # APPLICATION LOGGING
    # ==========================================

    from logging_config import configure_logging

    configure_logging(app)


    # MARKETNOVA_WEBSITE_SEO_V1
    from website_seo import install_website_seo
    install_website_seo(app)

    return app


# ==============================================
# CREATE FLASK APPLICATION
# ==============================================

app = create_app()


# ==============================================
# START APPLICATION SERVER
# ==============================================

if __name__ == "__main__":

    from launch_browser import launch_browser

    launch_browser()

    app.run(
        host=app.config["APP_HOST"],
        port=app.config["APP_PORT"],
        debug=app.config["DEBUG"]
    )


# ==============================================
# END OF MARKETNOVA AI APPLICATION
# ==============================================