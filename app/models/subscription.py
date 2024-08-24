from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP

from ..config import Base


class Subscription(Base):
    """
    __tablename__ = 'subscription'
    """
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False, unique=True)
    subscription_type_id = Column(Integer, ForeignKey('subscription_type.id'), nullable=False)
    start_date = Column(TIMESTAMP, default=datetime.now)
    end_date = Column(TIMESTAMP)
    status = Column(String, default='active')
    created_at = Column(TIMESTAMP, default=datetime.now)