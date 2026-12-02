
from pathlib import Path
from datetime import datetime
import ast
import shutil


# ==========================================
# MARKETNOVA AI - SESSION SECURITY
# Intelligence Beyond Data
# ==========================================

models_path = Path("models.py")
app_path = Path("app.py")

models_source = models_path.read_text(
    encoding="utf-8"
)

app_source = app_path.read_text(
    encoding="utf-8"
)

models_tree = ast.parse(models_source)
app_tree = ast.parse(app_source)


# ==========================================
# LOCATE USER MODEL
# ==========================================

user_class = next(

    (
        node for node in models_tree.body
        if isinstance(node, ast.ClassDef)
        and node.name == "User"
    ),

    None

)

if user_class is None:

    raise SystemExit(
        "User model not found. No changes made."
    )


if any(

    isinstance(node, ast.FunctionDef)
    and node.name == "get_id"

    for node in user_class.body

):

    raise SystemExit(
        "Custom session identity already exists. "
        "No changes made."
    )


# ==========================================
# SECURE SESSION IDENTITY
# ==========================================

identity_code = '''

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

'''


model_lines = models_source.splitlines(
    keepends=True
)

model_lines.insert(

    user_class.end_lineno,

    identity_code

)

updated_models = "".join(model_lines)


# ==========================================
# LOCATE EXISTING USER LOADER
# ==========================================

loaders = [

    node

    for node in ast.walk(app_tree)

    if isinstance(node, ast.FunctionDef)

    and any(

        ast.unparse(decorator)
        == "login_manager.user_loader"

        for decorator in node.decorator_list

    )

]

if len(loaders) != 1:

    raise SystemExit(
        "User loader not found uniquely. "
        "No changes made."
    )

loader = loaders[0]

indent = " " * loader.col_offset


# ==========================================
# SECURE USER SESSION VALIDATION
# ==========================================

loader_code = '''

def LOAD_FUNCTION(session_identity):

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

'''

loader_code = loader_code.replace(

    "LOAD_FUNCTION",

    loader.name

)

loader_code = "\n".join(

    indent + line if line else ""

    for line in loader_code.strip().splitlines()

) + "\n"


app_lines = app_source.splitlines(
    keepends=True
)

app_lines[

    loader.lineno - 1:
    loader.end_lineno

] = [loader_code]

updated_app = "".join(app_lines)


# ==========================================
# VALIDATE UPDATED PYTHON FILES
# ==========================================

compile(

    updated_models,

    "models.py",

    "exec"

)

compile(

    updated_app,

    "app.py",

    "exec"

)


# ==========================================
# CREATE SECURITY BACKUPS
# ==========================================

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

models_backup = Path(
    f"models.py.sessions_{timestamp}.bak"
)

app_backup = Path(
    f"app.py.sessions_{timestamp}.bak"
)

shutil.copy2(
    models_path,
    models_backup
)

shutil.copy2(
    app_path,
    app_backup
)


# ==========================================
# SAVE UPDATED SECURITY SYSTEM
# ==========================================

try:

    models_path.write_text(

        updated_models,

        encoding="utf-8"

    )

    app_path.write_text(

        updated_app,

        encoding="utf-8"

    )

except Exception:

    shutil.copy2(
        models_backup,
        models_path
    )

    shutil.copy2(
        app_backup,
        app_path
    )

    raise


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("--------------------------------------")
print("MARKETNOVA AI SESSION SECURITY")
print("--------------------------------------")
print("Security backups created")
print("Password-bound session identity added")
print("HMAC SHA-256 protection connected")
print("Secure user loader updated")
print("Inactive account rejection connected")
print("Unverified account rejection connected")
print("Old password sessions will be rejected")
print("Remember Me identity validation added")
print("Database structure preserved")
print("Python syntax validated")
print("--------------------------------------")
print("SESSION SECURITY UPDATE COMPLETE")
print("--------------------------------------")
