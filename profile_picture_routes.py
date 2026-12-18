# MARKETNOVA AI
# SECURE PROFILE PICTURE ROUTES

import re
import uuid

from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    request,
    redirect,
    url_for,
    flash,
    abort,
    send_file
)

from flask_login import login_required, current_user

from extensions import db, limiter

# MARKETNOVA_PROFILE_CLOUD_V1
from services.private_file_storage import (
    cloud_storage_enabled,
    save_private_file,
    read_private_file,
    delete_private_file
)
from io import BytesIO

from services.profile_picture_service import (
    process_profile_picture,
    ProfilePictureError
)


picture_bp = Blueprint(
    "profile_picture",
    __name__
)


def verify_account():

    if not current_user.is_authenticated:
        abort(401)

    if not current_user.is_active:
        abort(403)

    if not current_user.email_verified:
        abort(403)


def picture_directory():

    directory = (
        Path(current_app.instance_path)
        / "uploads"
        / "profile_pictures"
    ).resolve()

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    return directory


def safe_picture_path(filename):

    if not isinstance(filename, str):
        return None

    if not re.fullmatch(
        r"[a-f0-9]{32}\.jpg",
        filename
    ):
        return None

    directory = picture_directory()

    path = (directory / filename).resolve()

    if path.parent != directory:
        return None

    return path


def delete_picture(filename):

    path = safe_picture_path(filename)

    if path is not None:

        try:

            path.unlink(missing_ok=True)

        except OSError:

            current_app.logger.exception(
                "Profile picture cleanup failed."
            )


# UPLOAD OR CHANGE PROFILE PICTURE

@picture_bp.post("/profile/picture/upload")
@login_required
@limiter.limit("5 per minute")
def upload_picture():

    verify_account()

    old_picture = current_user.profile_picture

    new_filename = None
    created = False

    try:

        image_data = process_profile_picture(
            request.files.get("profile_picture")
        )

        new_filename = uuid.uuid4().hex + ".jpg"

        path = safe_picture_path(new_filename)

        if path is None:
            raise RuntimeError("Invalid image path.")

        if cloud_storage_enabled():
            save_private_file(
                "profile_pictures",
                new_filename,
                image_data,
                current_user.id
            )
            if old_picture and safe_picture_path(old_picture):
                delete_private_file(
                    "profile_pictures",
                    old_picture,
                    current_user.id
                )
        else:
            with path.open("xb") as file:

                created = True
                file.write(image_data)

        current_user.profile_picture = new_filename

        db.session.commit()

    except ProfilePictureError as error:

        db.session.rollback()

        flash(str(error), "error")

        return redirect(
            url_for("profile"),
            code=303
        )

    except Exception:

        db.session.rollback()

        if created:
            delete_picture(new_filename)

        current_app.logger.exception(
            "Profile picture upload failed."
        )

        flash(
            "Unable to upload profile picture.",
            "error"
        )

        return redirect(
            url_for("profile"),
            code=303
        )

    if old_picture != new_filename:

        delete_picture(old_picture)

    flash(
        "Profile picture updated successfully.",
        "success"
    )

    return redirect(
        url_for("profile"),
        code=303
    )


# REMOVE PROFILE PICTURE

@picture_bp.post("/profile/picture/remove")
@login_required
@limiter.limit("5 per minute")
def remove_picture():

    verify_account()

    old_picture = current_user.profile_picture

    try:

        if cloud_storage_enabled() and old_picture:
            if safe_picture_path(old_picture):
                delete_private_file(
                    "profile_pictures",
                    old_picture,
                    current_user.id
                )

        current_user.profile_picture = None

        db.session.commit()

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Profile picture removal failed."
        )

        flash(
            "Unable to remove profile picture.",
            "error"
        )

        return redirect(
            url_for("profile"),
            code=303
        )

    delete_picture(old_picture)

    flash(
        "Profile picture removed successfully.",
        "success"
    )

    return redirect(
        url_for("profile"),
        code=303
    )


# PRIVATE PROFILE PICTURE DISPLAY

@picture_bp.get("/profile/picture")
@login_required
@limiter.limit("60 per minute")
def view_picture():

    verify_account()

    path = safe_picture_path(
        current_user.profile_picture
    )

    if path is None:
        abort(404)

    if cloud_storage_enabled():
        content = read_private_file(
            "profile_pictures",
            current_user.profile_picture,
            current_user.id
        )
        if content is None:
            abort(404)
        picture_source = BytesIO(content)
    else:
        if not path.is_file():
            abort(404)
        picture_source = path

    response = send_file(
        picture_source,
        mimetype="image/jpeg",
        conditional=False,
        etag=False,
        max_age=0
    )

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
    
    )

    response.headers["Cross-Origin-Resource-Policy"] = (
        "same-origin"
    )

    return response