from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, Integer, String, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text

class SubscriptionType(Base):
    """
    Create the subscription types table.
    """
    __tablename__ = 'subscription_types'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)
    duration_in_days: Mapped[int] = mapped_column(Integer)
    restriction_statement: Mapped[str] = mapped_column(String(255))
    is_cooperate: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

    #define relationship with the other tables
    subscription = relationship("Subscription", back_populates="subscription_types")
    