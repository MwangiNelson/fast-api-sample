import logging
from datetime import datetime
from typing import List, Optional, TypeVar, Union
from pydantic import BaseModel
from enum import Enum


#refrencing this model in the user schema
# class User(Base):
#     """
#     Create the user table.
    
#     Args:
#         Base: The base class from the config file.
    
#     Returns:
#         None
#     """
    
#     __tablename__ = 'users'
    
#     id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
#     fname: Mapped[str] = mapped_column(VARCHAR(255))
#     lname: Mapped[str] = mapped_column(VARCHAR(255))
#     email: Mapped[str] = mapped_column(VARCHAR(255), unique=True)
#     password_hash: Mapped[str] = mapped_column(VARCHAR(255))
#     role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
#     corporate_id: Mapped[Optional[int]] = mapped_column(ForeignKey("corporate.id"), nullable=True)
#     verified: Mapped[bool] = mapped_column(default=False, nullable=False)
#     updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))
#     created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
#     reset_code: Mapped[str] = mapped_column(VARCHAR(255), nullable=True)
#     reset_code_expires: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
#     subscriptions_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subscriptions.id"), nullable=True)
    
#     # define user relationship with other tables
#     role = relationship("Role", back_populates="users")
#     corporate = relationship("Corporate", back_populates="users")
#     subscriptions = relationship("Subscription", back_populates="user")
#     api_keys = relationship("ApiKey", back_populates="user")

class UserSchema(BaseModel):
    id: int
    fname: str
    lname: str
    email: str
    role_id: int
    corporate_id: Optional[int]
    verified: bool
    updated_at: datetime
    created_at: datetime
    reset_code: Optional[str]
    reset_code_expires: Optional[datetime]
    subscriptions_id: Optional[int]

    class Config:
        orm_mode = True


class RegisterRegularUser(BaseModel):
    fname: str
    lname: str
    email: str
    password: str
    subscriptions_id: Optional[int]

class RegisterCorporateUser(BaseModel):
    fname: str
    lname: str
    email: str
    password: str
    corporate_id: int
    subscriptions_id: Optional[int]
    role_id: int

class RegisterCorporate(BaseModel):
    name: str
    email: str
    password: str
    corporate_id: int
    subscriptions_id: Optional[int]
    role_id: int
    address: str
    billing_info: str
