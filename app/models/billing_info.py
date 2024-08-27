from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text


class BillingInfo(Base):
    __tablename__ = 'billing_info'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'), nullable=True)
    corporate_id: Mapped[int] = mapped_column(Integer, ForeignKey('corporates.id'), nullable=True)
    payment_method_id: Mapped[int] = mapped_column(Integer, ForeignKey('payment_methods.id'))
    billing_details: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))

    # Relationships
    user = relationship("User", back_populates="billing_info")
    corporate = relationship("Corporate", back_populates="billing_info")
    payment_methods = relationship("PaymentMethods", back_populates="billing_info")