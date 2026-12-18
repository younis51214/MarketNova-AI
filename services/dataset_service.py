
from pathlib import Path
from datetime import datetime, timezone

from flask import current_app

from flask_login import current_user

from access_control import (
    get_effective_plan,
    is_verified_account
)

from plan_permissions import get_plan_limits
from werkzeug.utils import secure_filename

from extensions import db

# MARKETNOVA_DATASET_CLOUD_V1
from services.private_file_storage import (
    cloud_storage_enabled,
    save_private_file,
    materialize_private_file
)
from models import User
from dataset_models import Dataset

import hashlib
import uuid
import zipfile


# ==========================================
# MARKETNOVA AI - SECURE DATASET SERVICE
# Intelligence Beyond Data
# ==========================================


ALLOWED_EXTENSIONS = {
    "csv",
    "xlsx",
    "json"
}

MAX_FILE_SIZE = 15 * 1024 * 1024

MAX_USER_STORAGE = 250 * 1024 * 1024

MAX_DATASETS = 50

CHUNK_SIZE = 64 * 1024


# ==========================================
# CUSTOM DATASET ERROR
# ==========================================

class DatasetError(Exception):

    pass


# ==========================================
# PRIVATE STORAGE DIRECTORY
# ==========================================

def get_upload_directory():

    directory = (
        Path(current_app.instance_path)
        / "uploads"
        / "datasets"
    )

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    return directory.resolve()


# ==========================================
# VALIDATE FILE EXTENSION
# ==========================================

def get_file_extension(filename):

    if not filename or "." not in filename:

        raise DatasetError(
            "Please select a valid dataset file."
        )

    extension = filename.rsplit(
        ".", 1
    )[1].lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise DatasetError(
            "Unsupported file format. "
            "Only CSV, XLSX and JSON are allowed."
        )

    return extension


# ==========================================
# VALIDATE USER ACCOUNT
# ==========================================

def validate_user(user_id):

    user = db.session.get(
        User,
        user_id
    )

    if (
        user is None
        or not user.is_active
        or not user.email_verified
    ):

        raise DatasetError(
            "A verified account is required."
        )

    return user


# ==========================================
# CHECK USER STORAGE
# ==========================================

def get_user_storage(user_id):

    total = db.session.query(

        db.func.sum(Dataset.file_size)

    ).filter(

        Dataset.user_id == user_id

    ).scalar()

    return int(total or 0)


# ==========================================
# BASIC FILE CONTENT VALIDATION
# ==========================================

def validate_file_content(path, extension):

    if extension == "xlsx":

        if not zipfile.is_zipfile(path):

            raise DatasetError(
                "Invalid Excel file."
            )

        with zipfile.ZipFile(path) as archive:

            entries = archive.infolist()

            if len(entries) > 2000:

                raise DatasetError(
                    "Excel archive is too complex."
                )

            expanded_size = sum(
                entry.file_size
                for entry in entries
            )

            if expanded_size > 100 * 1024 * 1024:

                raise DatasetError(
                    "Excel file expands beyond "
                    "the permitted size."
                )

            names = set(archive.namelist())

            required = {
                "[Content_Types].xml",
                "xl/workbook.xml"
            }

            if not required.issubset(names):

                raise DatasetError(
                    "Invalid Excel workbook."
                )

            if any(
                entry.flag_bits & 1
                for entry in entries
            ):

                raise DatasetError(
                    "Encrypted Excel files "
                    "are not supported."
                )

            if any(
                "vbaproject" in name.lower()
                for name in names
            ):

                raise DatasetError(
                    "Macro-enabled workbooks "
                    "are not supported."
                )

        return


    # VALIDATE TEXT-BASED DATASETS

    with path.open("rb") as file:

        sample = file.read(65536)

    if not sample:

        raise DatasetError(
            "The uploaded file is empty."
        )

    if b"\x00" in sample:

        raise DatasetError(
            "Invalid text dataset."
        )

    try:

        text = sample.decode("utf-8-sig")

    except UnicodeDecodeError:

        # A sample can end inside a UTF-8 character.

        try:

            text = sample.decode(
                "utf-8-sig",
                errors="ignore"
            )

            with path.open(
                "r",
                encoding="utf-8-sig"
            ) as file:

                while file.read(65536):

                    pass

        except UnicodeDecodeError:

            raise DatasetError(
                "Please use UTF-8 encoded files."
            )

    if extension == "json":

        if not text.lstrip().startswith(
            ("[", "{")
        ):

            raise DatasetError(
                "Invalid JSON dataset."
            )


# ==========================================
# SECURE DATASET UPLOAD
# ==========================================



# MARKETNOVA_DYNAMIC_STORAGE_V1

def get_dataset_plan_limits(user_id):

    if not is_verified_account():

        raise DatasetError(
            "A verified account is required."
        )

    if current_user.id != user_id:

        raise DatasetError(
            "Unauthorized storage access."
        )

    plan = get_effective_plan()

    limits = get_plan_limits(plan)

    required_keys = (
        "dataset_files",
        "max_file_size_mb",
        "storage_mb"
    )

    for key in required_keys:

        value = limits.get(key)

        if type(value) is not int or value <= 0:

            raise DatasetError(
                "Storage configuration is unavailable."
            )

    return {

        "plan": plan,

        "maximum_datasets": min(
            limits["dataset_files"],
            MAX_DATASETS
        ),

        "maximum_file_size": min(
            limits["max_file_size_mb"] * 1024 * 1024,
            MAX_FILE_SIZE
        ),

        "maximum_storage": min(
            limits["storage_mb"] * 1024 * 1024,
            MAX_USER_STORAGE
        )

    }


def upload_dataset(user_id, uploaded_file):

    saved_path = None

    try:

        validate_user(user_id)

        plan_limits = get_dataset_plan_limits(
            user_id
        )

        maximum_datasets = (
            plan_limits["maximum_datasets"]
        )

        maximum_file_size = (
            plan_limits["maximum_file_size"]
        )

        maximum_storage = (
            plan_limits["maximum_storage"]
        )

        if (
            uploaded_file is None
            or not uploaded_file.filename
        ):

            raise DatasetError(
                "Please select a dataset."
            )

        extension = get_file_extension(
            uploaded_file.filename
        )

        original_filename = secure_filename(
            uploaded_file.filename
        )

        if not original_filename:

            raise DatasetError(
                "Invalid filename."
            )

        if len(original_filename) > 255:

            raise DatasetError(
                "Filename is too long."
            )


        # CHECK DATASET LIMIT

        dataset_count = Dataset.query.filter_by(

            user_id=user_id

        ).count()

        if dataset_count >= maximum_datasets:

            raise DatasetError(
                f"Your plan allows a maximum of "
                f"{maximum_datasets} datasets. "
                "Upgrade your subscription to upload more."
            )


        # CHECK STORAGE QUOTA

        used_storage = get_user_storage(
            user_id
        )

        remaining_storage = (
            maximum_storage - used_storage
        )

        if remaining_storage <= 0:

            raise DatasetError(
                "Your subscription storage is full. "
                "Upgrade your plan to increase storage."
            )


        # GENERATE UNIQUE PRIVATE FILENAME

        public_id = uuid.uuid4().hex

        stored_filename = (
            f"{public_id}.{extension}"
        )

        directory = get_upload_directory()

        candidate_path = (
            directory / stored_filename
        )


        # STREAM FILE WITH SIZE LIMIT

        file_size = 0

        file_hash = hashlib.sha256()

        with candidate_path.open("xb") as output:

            saved_path = candidate_path

            while True:

                chunk = uploaded_file.stream.read(
                    CHUNK_SIZE
                )

                if not chunk:

                    break

                file_size += len(chunk)

                if file_size > maximum_file_size:

                    raise DatasetError(
                        f"Your plan allows files up to "
                        f"{maximum_file_size // (1024 * 1024)} MB. "
                        "Select a smaller file or upgrade your plan."
                    )

                if file_size > remaining_storage:

                    raise DatasetError(
                        "Your storage quota "
                        "would be exceeded."
                    )

                file_hash.update(chunk)

                output.write(chunk)


        if file_size == 0:

            raise DatasetError(
                "The uploaded dataset is empty."
            )


        # VALIDATE BASIC FILE CONTENT

        validate_file_content(
            saved_path,
            extension
        )


        # GENERATE SHA-256 CHECKSUM

        checksum = file_hash.hexdigest()


        # PREVENT DUPLICATE UPLOADS

        existing_dataset = Dataset.query.filter_by(

            user_id=user_id,

            file_hash=checksum

        ).first()

        if existing_dataset:

            raise DatasetError(
                "You have already uploaded "
                "this dataset."
            )


        # CREATE DATABASE RECORD

        dataset = Dataset(

            public_id=public_id,

            user_id=user_id,

            dataset_name=Path(
                original_filename
            ).stem,

            original_filename=original_filename,

            stored_filename=stored_filename,

            file_extension=extension,

            file_size=file_size,

            file_hash=checksum,

            status="uploaded"

        )

        if cloud_storage_enabled():
            save_private_file(
                "datasets",
                stored_filename,
                saved_path.read_bytes(),
                user_id
            )

        db.session.add(dataset)

        db.session.commit()

        return True, dataset, (
            "Dataset uploaded successfully."
        )


    except DatasetError as error:

        db.session.rollback()

        if saved_path is not None:

            saved_path.unlink(missing_ok=True)

        return False, None, str(error)


    except Exception:

        db.session.rollback()

        if saved_path is not None:

            saved_path.unlink(missing_ok=True)

        current_app.logger.exception(
            "Dataset upload failed."
        )

        return False, None, (
            "Unable to upload dataset. "
            "Please try again."
        )


# ==========================================
# RETRIEVE USER'S DATASETS
# ==========================================

def get_user_datasets(user_id):

    validate_user(user_id)

    return Dataset.query.filter_by(

        user_id=user_id

    ).order_by(

        Dataset.created_at.desc()

    ).all()


# ==========================================
# VERIFY DATASET OWNERSHIP
# ==========================================

def get_owned_dataset(user_id, public_id):

    validate_user(user_id)

    return Dataset.query.filter_by(

        user_id=user_id,

        public_id=public_id

    ).first()


# ==========================================
# RETRIEVE PRIVATE DATASET PATH
# ==========================================

def get_dataset_path(user_id, public_id):

    dataset = get_owned_dataset(
        user_id,
        public_id
    )

    if dataset is None:

        raise DatasetError(
            "Dataset not found."
        )

    directory = get_upload_directory()

    path = (
        directory / dataset.stored_filename
    ).resolve()

    if path.parent != directory:

        raise DatasetError(
            "Invalid dataset storage path."
        )

    if cloud_storage_enabled():
        if not materialize_private_file(
            "datasets",
            dataset.stored_filename,
            user_id,
            path
        ):
            raise DatasetError("Dataset file is unavailable.")

    if not path.is_file():

        raise DatasetError(
            "Dataset file is unavailable."
        )

    return path


# ==========================================
# USER STORAGE STATISTICS
# ==========================================

def get_storage_statistics(user_id):

    validate_user(user_id)

    limits = get_dataset_plan_limits(user_id)

    maximum_storage = limits["maximum_storage"]

    maximum_datasets = limits["maximum_datasets"]

    maximum_file_size = limits["maximum_file_size"]

    used = get_user_storage(user_id)

    count = Dataset.query.filter_by(

        user_id=user_id

    ).count()

    remaining_storage = max(

        0,

        maximum_storage - used

    )

    remaining_datasets = max(

        0,

        maximum_datasets - count

    )

    return {

        "plan": limits["plan"],

        "dataset_count": count,

        "maximum_datasets": maximum_datasets,

        "remaining_datasets": remaining_datasets,

        "used_bytes": used,

        "maximum_bytes": maximum_storage,

        "remaining_bytes": remaining_storage,

        "used_mb": round(
            used / (1024 * 1024),
            2
        ),

        "maximum_mb": round(
            maximum_storage / (1024 * 1024),
            2
        ),

        "remaining_mb": round(
            remaining_storage / (1024 * 1024),
            2
        ),

        "maximum_file_size_mb": (
            maximum_file_size // (1024 * 1024)
        ),

        "usage_percentage": round(
            used / maximum_storage * 100,
            2
        ),

        "storage_limit_reached": (
            used >= maximum_storage
        ),

        "dataset_limit_reached": (
            count >= maximum_datasets
        ),

        "upload_available": (
            remaining_storage > 0
            and remaining_datasets > 0
        ),

        "upgrade_url": "/pricing",

        "usage_url": "/usage-limits"

    }

