from datetime import datetime
from typing import Optional

from sqlalchemy import text, Enum, ForeignKey
from sqlalchemy.dialects.mysql import VARCHAR, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config import Base  # Import the Base from your config
# from .subscription import Subscription
from .corporate import Corporate
from .role import Role

from .api_key import ApiKey

from .wallet import Wallet

from .payment_methods import PaymentMethod


class User(Base):
    """
    Create the user table.
    
    Args:
        Base: The base class from the config file.
    
    Returns:
        None
    """
    
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    fname: Mapped[str] = mapped_column(VARCHAR(255))
    lname: Mapped[str] = mapped_column(VARCHAR(255))
    email: Mapped[str] = mapped_column(VARCHAR(255), unique=True)
    password_hash: Mapped[str] = mapped_column(VARCHAR(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    corporate_id: Mapped[Optional[int]] = mapped_column(ForeignKey("corporates.id"), nullable=True)
    verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    reset_code: Mapped[str] = mapped_column(VARCHAR(255), nullable=True)
    reset_code_expires: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
    # subscriptions_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subscriptions.id"), nullable=True)
    
    # define user relationship with other tables
    role = relationship("Role", back_populates="users")
    corporate = relationship("Corporate", back_populates="users")
    subscriptions = relationship("Subscription", back_populates="user")
    api_key = relationship("ApiKey", back_populates="user")