
from datetime import datetime, timezone

from extensions import db

import uuid


# ==========================================
# MARKETNOVA AI - DATASET DATABASE MODELS
# Intelligence Beyond Data
# ==========================================


def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


def generate_dataset_id():

    return uuid.uuid4().hex


# ==========================================
# DATASET MODEL
# ==========================================

class Dataset(db.Model):

    __tablename__ = "datasets"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    public_id = db.Column(
        db.String(32),
        unique=True,
        nullable=False,
        index=True,
        default=generate_dataset_id
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    dataset_name = db.Column(
        db.String(255),
        nullable=False
    )

    original_filename = db.Column(
        db.String(255),
        nullable=False
    )

    stored_filename = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    file_extension = db.Column(
        db.String(10),
        nullable=False
    )

    file_size = db.Column(
        db.BigInteger,
        nullable=False,
        default=0
    )

    file_hash = db.Column(
        db.String(64),
        nullable=True
    )

    row_count = db.Column(
        db.Integer,
        default=0
    )

    column_count = db.Column(
        db.Integer,
        default=0
    )

    missing_values = db.Column(
        db.BigInteger,
        default=0
    )

    duplicate_rows = db.Column(
        db.Integer,
        default=0
    )

    numeric_columns = db.Column(
        db.Integer,
        default=0
    )

    categorical_columns = db.Column(
        db.Integer,
        default=0
    )

    data_quality_score = db.Column(
        db.Float,
        nullable=True
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="uploaded"
    )

    description = db.Column(
        db.Text,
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
        onupdate=utc_now
    )

    analyzed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    owner = db.relationship(
        "User",
        backref="datasets"
    )

    analyses = db.relationship(
        "DatasetAnalysis",
        backref="dataset",
        cascade="all, delete-orphan",
        lazy=True
    )

    exports = db.relationship(
        "DatasetExport",
        backref="dataset",
        cascade="all, delete-orphan",
        lazy=True
    )


    @property
    def file_size_mb(self):

        return round(
            self.file_size / (1024 * 1024),
            2
        )


    @property
    def is_analyzed(self):

        return self.status == "analyzed"


    def __repr__(self):

        return f"<Dataset {self.public_id}>"


# ==========================================
# DATASET ANALYSIS MODEL
# ==========================================

class DatasetAnalysis(db.Model):

    __tablename__ = "dataset_analyses"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    dataset_id = db.Column(
        db.Integer,
        db.ForeignKey("datasets.id"),
        nullable=False,
        index=True
    )

    analysis_type = db.Column(
        db.String(50),
        nullable=False,
        default="exploratory"
    )

    column_information = db.Column(
        db.JSON,
        default=dict
    )

    statistical_summary = db.Column(
        db.JSON,
        default=dict
    )

    missing_value_summary = db.Column(
        db.JSON,
        default=dict
    )

    correlation_matrix = db.Column(
        db.JSON,
        default=dict
    )

    outlier_summary = db.Column(
        db.JSON,
        default=dict
    )

    chart_data = db.Column(
        db.JSON,
        default=dict
    )

    intelligent_insights = db.Column(
        db.JSON,
        default=list
    )

    recommendations = db.Column(
        db.JSON,
        default=list
    )

    processing_time = db.Column(
        db.Float,
        default=0
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )

    error_message = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )


    def __repr__(self):

        return f"<DatasetAnalysis {self.id}>"


# ==========================================
# DATASET EXPORT MODEL
# ==========================================

class DatasetExport(db.Model):

    __tablename__ = "dataset_exports"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    public_id = db.Column(
        db.String(32),
        unique=True,
        nullable=False,
        default=generate_dataset_id
    )

    dataset_id = db.Column(
        db.Integer,
        db.ForeignKey("datasets.id"),
        nullable=False,
        index=True
    )

    export_type = db.Column(
        db.String(30),
        nullable=False
    )

    export_format = db.Column(
        db.String(10),
        nullable=False
    )

    stored_filename = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    file_size = db.Column(
        db.BigInteger,
        default=0
    )

    download_count = db.Column(
        db.Integer,
        default=0
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=True
    )


    @property
    def is_expired(self):

        if self.expires_at is None:

            return False

        return self.expires_at <= utc_now()


    def __repr__(self):

        return f"<DatasetExport {self.public_id}>"
