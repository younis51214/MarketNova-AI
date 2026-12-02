from datetime import datetime, timezone

from extensions import db


# ==============================================
# UTC DATE HELPER
# ==============================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ==============================================
# USAGE COUNTER MODEL
# ==============================================

class UsageCounter(db.Model):

    __tablename__ = "usage_counters"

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

    resource = db.Column(
        db.String(50),
        nullable=False
    )

    period_type = db.Column(
        db.String(20),
        nullable=False
    )

    period_start = db.Column(
        db.DateTime,
        nullable=False
    )

    period_end = db.Column(
        db.DateTime,
        nullable=False
    )

    usage_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )


    # ==========================================
    # DATABASE SECURITY CONSTRAINTS
    # ==========================================

    __table_args__ = (

        db.UniqueConstraint(

            "user_id",

            "resource",

            "period_type",

            "period_start",

            name="uq_user_resource_period"

        ),

        db.CheckConstraint(

            "usage_count >= 0",

            name="ck_usage_non_negative"

        ),

        db.CheckConstraint(

            "period_type IN ('daily', 'monthly')",

            name="ck_usage_period_type"

        ),

        db.CheckConstraint(

            "resource IN "
            "('daily_analyses', "
            "'monthly_ai_requests', "
            "'monthly_report_exports')",

            name="ck_usage_resource"

        ),

        db.CheckConstraint(

            "(resource = 'daily_analyses' "
            "AND period_type = 'daily') "
            "OR "
            "(resource IN "
            "('monthly_ai_requests', "
            "'monthly_report_exports') "
            "AND period_type = 'monthly')",

            name="ck_usage_resource_period"

        ),

        db.CheckConstraint(

            "period_end > period_start",

            name="ck_usage_period_dates"

        ),

        db.Index(

            "ix_usage_user_resource",

            "user_id",

            "resource"

        ),

    )


    # ==========================================
    # CURRENT PERIOD VALIDITY
    # ==========================================

    @property
    def is_current_period(self):

        now = utc_now()

        return (

            self.period_start <= now

            and now < self.period_end

        )


    # ==========================================
    # SERIALIZE USAGE INFORMATION
    # ==========================================

    def to_dict(self):

        return {

            "resource": self.resource,

            "period_type": self.period_type,

            "usage_count": self.usage_count,

            "period_start":
                self.period_start.isoformat() + "Z",

            "period_end":
                self.period_end.isoformat() + "Z",

            "is_current_period":
                self.is_current_period

        }


    def __repr__(self):

        return (

            f"<UsageCounter "

            f"{self.resource}: "

            f"{self.usage_count}>"

        )