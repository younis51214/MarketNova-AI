from datetime import datetime, timezone
from uuid import uuid4

from extensions import db


class AnalysisHistory(db.Model):

    __tablename__ = "analysis_history"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    public_id = db.Column(
        db.String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid4())
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    feature = db.Column(
        db.String(64),
        nullable=False
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    dataset_id = db.Column(
        db.String(64),
        nullable=True
    )

    result_json = db.Column(
        db.Text,
        nullable=False
    )

    result_size = db.Column(
        db.Integer,
        nullable=False
    )

    engine_version = db.Column(
        db.String(30),
        nullable=False,
        default="1.0.0"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (

        db.Index(
            "ix_analysis_history_user_created",
            "user_id",
            "created_at"
        ),

        db.Index(
            "ix_analysis_history_user_feature",
            "user_id",
            "feature"
        ),

        db.CheckConstraint(
            "result_size > 0",
            name="ck_analysis_history_positive_size"
        ),
    )

    def to_summary(self):

        created = self.created_at

        if created.tzinfo is None:

            created = created.replace(
                tzinfo=timezone.utc
            )

        return {

            "public_id": self.public_id,

            "feature": self.feature,

            "title": self.title,

            "dataset_id": self.dataset_id,

            "engine_version": self.engine_version,

            "result_size": self.result_size,

            "created_at": created.isoformat()
        }