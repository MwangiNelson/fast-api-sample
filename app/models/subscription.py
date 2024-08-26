from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship

from ..config import Base

from .subscription_type import Subscription_type



class Subscription(Base):
    """
    Subscription model.
    """
    __tablename__ = 'subscription'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False, unique=True)
    subscription_type_id = Column(Integer, ForeignKey('subscription_type.id'), nullable=False)
    start_date = Column(TIMESTAMP, default=datetime.now)
    end_date = Column(TIMESTAMP)
    status = Column(String, default='active')
    created_at = Column(TIMESTAMP, default=datetime.now)

    # define relationship with the other tables
    subscription_type = relationship("SubscriptionType", back_populates="subscription")
    user = relationship("User", back_populates="subscriptions")