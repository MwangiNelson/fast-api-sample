from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, Column, Integer, String, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text

# from .subscription import Subscription

class Subscription_type(Base):
    """
    __tablename__ = 'subscription_type'
    """
    __tablename__ = 'subscription_type'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    amount = Column(Integer)
    duration = Column(Integer)
    duration_period = Column(String)
    restriction_statement = Column(String)
    is_cooperate = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, default=datetime.now)
    updated_at = Column(TIMESTAMP, default=datetime.now, onupdate=datetime.now)

    #define relationship with the other tables
    subscription = relationship("Subscription", back_populates="subscription_type")
    