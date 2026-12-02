# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION CHANGE DATABASE MODEL
# Intelligence Beyond Data
# ==============================================

from datetime import datetime, timezone

from extensions import db


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


class SubscriptionChange(db.Model):

    __tablename__ = "subscription_changes"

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

    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey("demo_subscriptions.id"),
        nullable=False,
        index=True
    )

    current_plan = db.Column(
        db.String(20),
        nullable=False
    )

    target_plan = db.Column(
        db.String(20),
        nullable=False
    )

    change_type = db.Column(
        db.String(20),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    payment_status = db.Column(
        db.String(20),
        nullable=False,
        default="not_required"
    )

    payment_id = db.Column(
        db.Integer,
        db.ForeignKey("payment_transactions.id"),
        nullable=True,
        unique=True
    )

    requested_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    effective_at = db.Column(
        db.DateTime,
        nullable=False,
        index=True
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    cancelled_at = db.Column(
        db.DateTime,
        nullable=True
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    subscription_mode = db.Column(
        db.String(20),
        nullable=False,
        default="test"
    )

    # ==========================================
    # DATABASE SECURITY CONSTRAINTS
    # ==========================================

    __table_args__ = (

        db.CheckConstraint(
            "current_plan IN "
            "('starter','growth','scale')",
            name="ck_change_current_plan"
        ),

        db.CheckConstraint(
            "target_plan IN "
            "('free','starter','growth','scale')",
            name="ck_change_target_plan"
        ),

        db.CheckConstraint(
            "change_type IN "
            "('downgrade','cancel','renew')",
            name="ck_subscription_change_type"
        ),

        db.CheckConstraint(
            "status IN "
            "('pending','awaiting_payment',"
            "'completed','cancelled','failed')",
            name="ck_subscription_change_status"
        ),

        db.CheckConstraint(
            "payment_status IN "
            "('not_required','pending',"
            "'verified','failed')",
            name="ck_change_payment_status"
        ),

        db.CheckConstraint(
            "subscription_mode = 'test'",
            name="ck_subscription_change_mode"
        ),

        db.CheckConstraint(
            "effective_at >= requested_at",
            name="ck_subscription_change_dates"
        ),

        db.Index(
            "uq_pending_subscription_change",
            "user_id",
            unique=True,
            sqlite_where=db.text(
                "status IN "
                "('pending','awaiting_payment')"
            )
        ),

        db.Index(
            "ix_subscription_change_schedule",
            "status",
            "effective_at"
        )

    )

    # ==========================================
    # SAFE SERIALIZATION
    # ==========================================

    def to_dict(self):

        def format_date(value):

            if value is None:
                return None

            return value.isoformat() + "Z"

        return {

            "id": self.id,

            "current_plan": self.current_plan,

            "target_plan": self.target_plan,

            "change_type": self.change_type,

            "status": self.status,

            "payment_status": self.payment_status,

            "requested_at": format_date(
                self.requested_at
            ),

            "effective_at": format_date(
                self.effective_at
            ),

            "completed_at": format_date(
                self.completed_at
            ),

            "cancelled_at": format_date(
                self.cancelled_at
            ),

            "subscription_mode": (
                self.subscription_mode
            )

        }