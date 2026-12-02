import json

from uuid import UUID

from flask_login import current_user

from sqlalchemy import func

from extensions import db

from analysis_history_models import AnalysisHistory

from access_control import (
    is_verified_account,
    can_access_feature
)


class AnalysisHistoryService:

    MAX_RESULT_BYTES = 512 * 1024

    MAX_HISTORY_RECORDS = 500

    MAX_STORAGE_BYTES = 25 * 1024 * 1024

    ALLOWED_FEATURES = frozenset({

        "analytics",
        "ai-assistant",
        "predictions",
        "competitors",
        "health-score",
        "revenue-leakage",
        "budget",
        "datasets",
        "content",
        "customers",
        "seo",
        "simulator",
        "reports",
        "roadmap",
        "risk",
        "opportunities",
        "automation"
    })

    @staticmethod
    def require_account():

        if not current_user.is_authenticated:

            raise PermissionError(
                "Authentication required."
            )

        if not is_verified_account():

            raise PermissionError(
                "Verified account required."
            )

        return current_user.id

    @classmethod
    def save(
        cls,
        feature,
        title,
        result,
        dataset_id=None,
        engine_version="1.0.0"
    ):

        user_id = cls.require_account()

        if feature not in cls.ALLOWED_FEATURES:

            raise ValueError("Invalid feature.")

        if not can_access_feature(feature):

            raise PermissionError(
                "Feature access denied."
            )

        if (
            not isinstance(title, str)
            or not 1 <= len(title.strip()) <= 150
        ):

            raise ValueError("Invalid analysis title.")

        if not isinstance(result, dict):

            raise ValueError("Invalid analysis result.")

        if result.get("success") is not True:

            raise ValueError(
                "Only successful analyses can be saved."
            )

        if dataset_id is not None:

            if (
                not isinstance(dataset_id, str)
                or not 1 <= len(dataset_id) <= 64
            ):

                raise ValueError(
                    "Invalid dataset identifier."
                )

        if (
            not isinstance(engine_version, str)
            or not 1 <= len(engine_version) <= 30
        ):

            raise ValueError("Invalid engine version.")

        serialized = json.dumps(

            result,

            ensure_ascii=False,

            allow_nan=False,

            separators=(",", ":")
        )

        result_size = len(
            serialized.encode("utf-8")
        )

        if result_size > cls.MAX_RESULT_BYTES:

            raise ValueError(
                "Analysis result exceeds history size limit."
            )

        try:

            count, used = db.session.query(

                func.count(AnalysisHistory.id),

                func.coalesce(
                    func.sum(AnalysisHistory.result_size),
                    0
                )

            ).filter(

                AnalysisHistory.user_id == user_id

            ).one()

            if count >= cls.MAX_HISTORY_RECORDS:

                raise ValueError(
                    "History record limit reached."
                )

            if used + result_size > cls.MAX_STORAGE_BYTES:

                raise ValueError(
                    "History storage limit reached."
                )

            record = AnalysisHistory(

                user_id=user_id,

                feature=feature,

                title=title.strip(),

                dataset_id=dataset_id,

                result_json=serialized,

                result_size=result_size,

                engine_version=engine_version
            )

            db.session.add(record)

            db.session.flush()

            summary = record.to_summary()

            db.session.commit()

            return summary

        except Exception:

            db.session.rollback()

            raise

    @classmethod
    def list_records(
        cls,
        page=1,
        per_page=20,
        feature=None
    ):

        user_id = cls.require_account()

        if type(page) is not int or not 1 <= page <= 500:

            raise ValueError("Invalid page.")

        if (
            type(per_page) is not int
            or not 1 <= per_page <= 50
        ):

            raise ValueError("Invalid page size.")

        query = AnalysisHistory.query.filter_by(
            user_id=user_id
        )

        if feature is not None:

            if feature not in cls.ALLOWED_FEATURES:

                raise ValueError("Invalid feature.")

            query = query.filter_by(
                feature=feature
            )

        total = query.count()

        records = query.order_by(

            AnalysisHistory.created_at.desc(),

            AnalysisHistory.id.desc()

        ).offset(

            (page - 1) * per_page

        ).limit(

            per_page

        ).all()

        return {

            "success": True,

            "records": [

                record.to_summary()

                for record in records
            ],

            "total": total,

            "page": page,

            "per_page": per_page,

            "has_next": page * per_page < total
        }

    @classmethod
    def get_owned_record(cls, public_id):

        user_id = cls.require_account()

        try:

            if not isinstance(public_id, str):

                raise ValueError

            normalized = str(UUID(public_id))

        except (ValueError, TypeError, AttributeError):

            raise ValueError(
                "Invalid history identifier."
            )

        record = AnalysisHistory.query.filter_by(

            public_id=normalized,

            user_id=user_id

        ).first()

        if record is None:

            raise LookupError(
                "Analysis record not found."
            )

        return record

    @classmethod
    def get_details(cls, public_id):

        record = cls.get_owned_record(
            public_id
        )

        return {

            "success": True,

            "analysis": record.to_summary(),

            "result": json.loads(
                record.result_json
            )
        }

    @classmethod
    def delete(cls, public_id):

        record = cls.get_owned_record(
            public_id
        )

        try:

            db.session.delete(record)

            db.session.commit()

            return {

                "success": True,

                "message": "Analysis deleted successfully."
            }

        except Exception:

            db.session.rollback()

            raise

    @classmethod
    def storage_statistics(cls):

        user_id = cls.require_account()

        count, used = db.session.query(

            func.count(AnalysisHistory.id),

            func.coalesce(
                func.sum(AnalysisHistory.result_size),
                0
            )

        ).filter(

            AnalysisHistory.user_id == user_id

        ).one()

        return {

            "record_count": int(count),

            "maximum_records": cls.MAX_HISTORY_RECORDS,

            "used_bytes": int(used),

            "maximum_bytes": cls.MAX_STORAGE_BYTES,

            "remaining_bytes": max(
                0,
                cls.MAX_STORAGE_BYTES - int(used)
            )
        }