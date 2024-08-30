from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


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


# Registration schema for corporate itself
class RegisterCorporate(BaseModel):
    name: str
    email: str
    password: str
    corporate_id: Optional[int] = None
    subscriptions_id: Optional[int] = None
    role_id: int
    address: str
    billing_info: str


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