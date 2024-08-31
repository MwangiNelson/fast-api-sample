from datetime import datetime
from typing import Optional, TypeVar, Generic
from pydantic import BaseModel, ConfigDict
from pydantic.generics import GenericModel


class ResponseSchema(BaseModel):
    """
    Base response schema to return a consistent response format.
    
    """
    status: str
    message: str
    data: dict | None = None
    status_code: int  


# Base user schema with common fields
class BaseUser(BaseModel):
    fname: str
    lname: str
    email: str
    password: str
    


# Corporate user inherits from base user and adds corporate-specific fields
class CorporateUser(BaseUser):
    corporate_id: int
    role_id: int


# Registration schema for regular user
class RegisterUser(BaseUser):
    pass


# Registration schema for corporate user
class RegisterCorporateUser(CorporateUser):
    pass


class RegisterCorporate(BaseModel):
    name: str
    email: str
    password: str
    corporate_id: Optional[int] = None
    subscriptions_id: Optional[int] = None
    role_id: int
    address: str
    billing_info: str


class UserSchema(BaseUser):
    id: int
    verified: bool
    updated_at: datetime
    created_at: datetime
    reset_code: Optional[str] = None
    reset_code_expires: Optional[datetime] = None
    role_id: int
    corporate_id: Optional[int] = None
    subscriptions_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class RegisterResponseSchema(BaseModel):
    """
    Schema to return upon successful user registration.
    Includes user details, verification status, and role information.
    """
    id: int
    fname: str
    lname: str
    email: str
    created_at: datetime
    updated_at: datetime
    verified: bool
    role: Optional[str] = None
    corporate_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class LoginResponseSchema(BaseModel):
    """
    Schema to return upon successful user login.
    Includes user details and a JWT token.
    """
    token: str
    user_role: str
    corporate_id: Optional[int] = None


class LoginSchema(BaseModel):
    """
    Schema to validate login credentials.
    """
    email: str
    password: str