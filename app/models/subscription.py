from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP, Enum
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from ..config import Base
from sqlalchemy.sql import text
from enum import Enum as PyEnum
from .subscription_type import SubscriptionType

# ENUMs for subscription status
class SubscriptionStatus(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

class Subscription(Base):
    """
    Subscription model.
    """
    __tablename__ = 'subscriptions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=True, unique=True)
    subscription_type_id = Column(Integer, ForeignKey(SubscriptionType.id), nullable=False, index=True)
    start_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    end_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
    status: Mapped[SubscriptionStatus] = mapped_column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))

    # define relationship with the other tables
    subscription_type = relationship("SubscriptionType", back_populates="subscription")
    user = relationship("User", back_populates="subscriptions")
    transactions = relationship("Transaction", back_populates="subscription")
