from datetime import datetime, timezone
from uuid import uuid4

from extensions import db


# ==============================================
# PAYMENT HELPERS
# ==============================================

def utc_now():
    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


def generate_transaction_id():
    return "MN-" + uuid4().hex.upper()


# ==============================================
# PAYMENT TRANSACTION MODEL
# ==============================================

class PaymentTransaction(db.Model):

    __tablename__ = "payment_transactions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    transaction_id = db.Column(
        db.String(40),
        unique=True,
        nullable=False,
        index=True,
        default=generate_transaction_id
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    plan_name = db.Column(
        db.String(50),
        nullable=False
    )

    billing_cycle = db.Column(
        db.String(20),
        nullable=False,
        default="monthly"
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="USD"
    )

    original_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    discount_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    total_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    payment_method = db.Column(
        db.String(50),
        nullable=False,
        default="simulated"
    )

    payment_provider = db.Column(
        db.String(50),
        nullable=False,
        default="marketnova_test"
    )

    payment_status = db.Column(
        db.String(30),
        nullable=False,
        default="pending",
        index=True
    )

    payment_mode = db.Column(
        db.String(20),
        nullable=False,
        default="test"
    )

    idempotency_key = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    failure_reason = db.Column(
        db.String(255),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    __table_args__ = (

        db.CheckConstraint(
            "original_amount >= 0",
            name="ck_payment_original_amount"
        ),

        db.CheckConstraint(
            "discount_amount >= 0",
            name="ck_payment_discount_amount"
        ),

        db.CheckConstraint(
            "total_amount >= 0",
            name="ck_payment_total_amount"
        ),

        db.CheckConstraint(
            "discount_amount <= original_amount",
            name="ck_payment_discount_limit"
        ),

        db.CheckConstraint(
            "total_amount = original_amount - discount_amount",
            name="ck_payment_amount_balance"
        ),

        db.CheckConstraint(
            "billing_cycle IN ('monthly', 'yearly')",
            name="ck_payment_billing_cycle"
        ),

        db.CheckConstraint(
            "payment_status IN "
            "('pending', 'succeeded', 'failed', 'cancelled')",
            name="ck_payment_status"
        ),

        db.CheckConstraint(
            "payment_mode = 'test'",
            name="ck_payment_test_only"
        ),

        db.CheckConstraint(
            "plan_name IN ('free', 'starter', 'growth', 'scale')",
            name="ck_payment_plan"
        ),

    )

    @property
    def is_successful(self):

        return self.payment_status == "succeeded"

    @property
    def is_test_payment(self):

        return self.payment_mode == "test"

    def to_dict(self):

        return {

            "transaction_id": self.transaction_id,

            "plan_name": self.plan_name,

            "billing_cycle": self.billing_cycle,

            "currency": self.currency,

            "original_amount": str(
                self.original_amount
            ),

            "discount_amount": str(
                self.discount_amount
            ),

            "total_amount": str(
                self.total_amount
            ),

            "payment_method": self.payment_method,

            "payment_provider": self.payment_provider,

            "payment_status": self.payment_status,

            "payment_mode": self.payment_mode,

            "created_at": (
                self.created_at.isoformat() + "Z"
                if self.created_at else None
            ),

            "completed_at": (
                self.completed_at.isoformat() + "Z"
                if self.completed_at else None
            )

        }

    def __repr__(self):

        return (
            f"<PaymentTransaction "
            f"{self.transaction_id}>"
        )


# ==============================================
# END OF PAYMENT DATABASE MODEL
# ==============================================