from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship

from ..config import Base

from .subscription_type import SubscriptionType
from sqlalchemy.sql import text
from sqlalchemy.orm import Mapped, mapped_column

from .subscription_type import SubscriptionType
from .user import User

class Subscription(Base):
    """
    Subscription model.
    """
    __tablename__ = 'subscriptions'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('user.id'), nullable=True, unique=True)
    corporate_id = Column(Integer, ForeignKey('corporate.id'), nullable=True, unique=True)
    subscription_type_id: Mapped[int] = mapped_column(Integer, ForeignKey('subscription_types.id'))
    start_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    end_date: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
    status = Column(String, default='active')
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))

    # define relationship with the other tables
    subscription_type = relationship("SubscriptionType", back_populates="subscription")
    user = relationship("User", back_populates="subscriptions")
    transactions = relationship("Transaction", back_populates="subscription")