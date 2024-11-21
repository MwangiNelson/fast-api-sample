from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP, Enum, CheckConstraint
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from typing import Optional
from ..config import Base
from sqlalchemy.sql import text
from enum import Enum as PyEnum
from .subscription_type import SubscriptionType
from .billing_detail import BillingDetails

# ENUMs for subscription status
class SubscriptionStatus(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PENDING = "pending"

class Subscription(Base):
    """
    Subscription model.
    """
    __tablename__ = 'subscriptions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    corporate_id: Mapped[int] = mapped_column(ForeignKey('corporates.id', ondelete="CASCADE"), nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete="CASCADE"), nullable=True)
    subscription_type_id = Column(Integer, ForeignKey(SubscriptionType.id), nullable=False, index=True)
    billing_details_id: Mapped[Optional[int]] = mapped_column(ForeignKey('billing_details.id', ondelete="CASCADE"), nullable=True)
    start_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    end_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
    status: Mapped[SubscriptionStatus] = mapped_column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE.value)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), onupdate=datetime.now)

    # define relationship with the other tables
    subscription_type = relationship("SubscriptionType", back_populates="subscription")
    user = relationship("User", back_populates="subscriptions")
    corporate = relationship("Corporate", back_populates="subscriptions")
    transactions = relationship("Transaction", back_populates="subscription")
    billing_details = relationship("BillingDetails", back_populates="subscription")

    __table_args__ = (
        CheckConstraint(
            "(user_id IS NULL AND corporate_id IS NOT NULL) OR (user_id IS NOT NULL AND corporate_id IS NULL)",
            name="check_user_or_corporate"
        ),
    )

    def __repr__(self):
        """Provides a detailed string representation of the Subscription object."""
        return (
            f"<Subscription(id={self.id}, user_id={self.user_id}, corporate_id={self.corporate_id}, "
            f"subscription_type_id={self.subscription_type_id}, billing_details_id={self.billing_details_id}, "
            f"start_date={self.start_date}, end_date={self.end_date}, status={self.status.value}, "
            f"created_at={self.created_at})>"
        )

