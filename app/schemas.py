from datetime import datetime
from typing import Optional, TypeVar, Generic
from pydantic import BaseModel, ConfigDict
from enum import Enum


class UserRole(Enum):
    """	
    Enum schema to represent the different user roles.
    """
    ADMIN = "Admin"
    REGULAR_USER = "RegularUser"
    CORPORATE_ADMIN = "CorporateAdmin"



class ResponseSchema(BaseModel):
    """
    Base response schema to return a consistent response format.
    
    """
    status: str
    message: str
    data: dict | None = None 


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


# Base schema with common user data fields
class BaseUserDataSchema(BaseModel):
    """
    Base schema representing common user data fields.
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

# User schema inherits from BaseUserDataSchema
class UserDataSchema(BaseUserDataSchema):
    """
    Schema representing the user data within responses.
    Inherits from BaseUserDataSchema to avoid redundancy.
    """
    # Additional fields specific to UserDataSchema can be added here if needed
    pass

# Registration response schema inherits from BaseUserDataSchema
class RegisterResponseSchema(BaseModel):
    """
    Schema to return upon successful user registration.
    Includes the status, user details, and a success message.
    """
    status: str
    data: Optional[dict] = None  # Data is expected to contain the user information encapsulated in a dict
    message: str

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


class ResetCodeSchema(BaseModel):
    """
    Schema to validate email for password reset.
    """
    email: str


class ResetPasswordSchema(BaseModel):
    """
    Schema to validate password reset credentials.
    """
    email: str
    reset_code: str
    new_password: str
