from datetime import datetime, timezone
from uuid import uuid4

from extensions import db


# ==============================================
# DATABASE HELPERS
# ==============================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


def generate_subscription_id():

    return "SUB-" + uuid4().hex.upper()


# ==============================================
# DEMO SUBSCRIPTION MODEL
# ==============================================

class DemoSubscription(db.Model):

    __tablename__ = "demo_subscriptions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    subscription_id = db.Column(
        db.String(40),
        unique=True,
        nullable=False,
        default=generate_subscription_id
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    payment_id = db.Column(
        db.Integer,
        db.ForeignKey("payment_transactions.id"),
        unique=True,
        nullable=False
    )

    plan_name = db.Column(
        db.String(20),
        nullable=False
    )

    billing_cycle = db.Column(
        db.String(20),
        nullable=False
    )

    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="USD"
    )

    subscription_status = db.Column(
        db.String(20),
        nullable=False,
        default="active",
        index=True
    )

    subscription_mode = db.Column(
        db.String(20),
        nullable=False,
        default="test"
    )

    auto_renew = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    start_date = db.Column(
        db.DateTime,
        nullable=False
    )

    end_date = db.Column(
        db.DateTime,
        nullable=False
    )

    cancelled_at = db.Column(
        db.DateTime,
        nullable=True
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

        db.CheckConstraint(
            "plan_name IN ('starter', 'growth', 'scale')",
            name="ck_demo_subscription_plan"
        ),

        db.CheckConstraint(
            "billing_cycle IN ('monthly', 'yearly')",
            name="ck_demo_subscription_billing"
        ),

        db.CheckConstraint(
            "subscription_status IN "
            "('active', 'expired', 'cancelled', 'replaced')",
            name="ck_demo_subscription_status"
        ),

        db.CheckConstraint(
            "subscription_mode = 'test'",
            name="ck_demo_subscription_mode"
        ),

        db.CheckConstraint(
            "amount > 0",
            name="ck_demo_subscription_amount"
        ),

        db.CheckConstraint(
            "currency = 'USD'",
            name="ck_demo_subscription_currency"
        ),

        db.CheckConstraint(
            "end_date > start_date",
            name="ck_demo_subscription_dates"
        ),

        db.CheckConstraint(
            "auto_renew = false",
            name="ck_demo_subscription_renewal"
        ),

        db.Index(
            "uq_demo_active_subscription",
            "user_id",
            unique=True,
            sqlite_where=db.text(
                "subscription_status = 'active'"
            )
        ),

    )


    # ==========================================
    # SUBSCRIPTION VALIDITY
    # ==========================================

    @property
    def is_valid(self):

        now = utc_now()

        return (

            self.subscription_status == "active"

            and self.subscription_mode == "test"

            and self.start_date <= now

            and now < self.end_date

        )


    # ==========================================
    # EXPIRY DETECTION
    # ==========================================

    @property
    def is_expired(self):

        return utc_now() >= self.end_date


    # ==========================================
    # REMAINING SUBSCRIPTION DAYS
    # ==========================================

    @property
    def remaining_days(self):

        seconds = (
            self.end_date - utc_now()
        ).total_seconds()

        return max(
            0,
            int((seconds + 86399) // 86400)
        )


    # ==========================================
    # SERIALIZE SUBSCRIPTION
    # ==========================================

    def to_dict(self):

        return {

            "subscription_id": self.subscription_id,

            "plan_name": self.plan_name,

            "billing_cycle": self.billing_cycle,

            "amount": format(self.amount, ".2f"),

            "currency": self.currency,

            "subscription_status":
                self.subscription_status,

            "subscription_mode":
                self.subscription_mode,

            "start_date":
                self.start_date.isoformat() + "Z",

            "end_date":
                self.end_date.isoformat() + "Z",

            "remaining_days":
                self.remaining_days,

            "is_valid": self.is_valid,

            "auto_renew": self.auto_renew

        }


    def __repr__(self):

        return (
            f"<DemoSubscription "
            f"{self.subscription_id}>"
        )