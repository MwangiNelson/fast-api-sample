from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List

from app.models.payment_methods import PaymentMethodType
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, validator
from app.models.corporate import VerificationStatus
from enum import Enum as PyEnum

class UserRole(Enum):
    """	
    Enum schema to represent the different user roles.
    """
    ADMIN = "Admin"
    REGULAR_USER = "RegularUser"
    CORPORATE_ADMIN = "CorporateAdmin"

class SubscriptionTypeEnum(Enum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    CORPORATE_BASIC = "corporate_basic"
    CORPORATE_PREMIUM = "corporate_premium"
    PAY_AS_YOU_GO = "pay_as_you_go"
    CORPORATE_PAYG = "corporate_payg"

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
    company_name: Optional[str] = Field(None, description="Name of the company if registering as a corporate admin")
    company_address: Optional[str] = Field(None, description="Address of the company if registering as a corporate admin")
    industry: Optional[str] = Field(None, description="Industry of the company if registering as a corporate admin")
    model_config = {
        "extra": "forbid"
    }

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
    is_blocked: bool
    verified: bool
    role: Optional[str] = None
    corporate_id: Optional[int] = None
    company_name: Optional[str] = None
    email_sent: Optional[bool] = None


    model_config = ConfigDict(from_attributes=True)


#update user schema
class UpdateUserSchema(BaseModel):
    """
    Schema to validate updating user details.
    """
    fname: Optional[str]= None
    lname: Optional[str]= None
    email: Optional[str]= None
    role_id: Optional[int]= None
    corporate_id: Optional[int]= None

    model_config = ConfigDict(from_attributes=True)

# User schema inherits from BaseUserDataSchema
class UserDataSchema(BaseUserDataSchema):
    """
    Schema representing the user data within responses.
    Inherits from BaseUserDataSchema to avoid redundancy.
    """
    # Additional fields specific to UserDataSchema can be added here if needed
    pass

class CorporateDataSchema(BaseModel):
    """
    Schema representing corporate data fields.
    """
    id: int
    company_name: str
    company_address: str
    industry: Optional[str] = None
    verification_status: VerificationStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CorporateAdminDataSchema(BaseModel):
    """
    Schema representing the complete response for corporate admin registration,
    including nested user and corporate data.
    """
    user: BaseUserDataSchema
    corporate: CorporateDataSchema

    model_config = ConfigDict(from_attributes=True)

    

class LoginResponseSchema(BaseModel):
    """
    Schema to return upon successful user login.
    Includes user details and a JWT token.
    """
    token: str
    refresh_token: str
    user_role: str
    corporate_id: Optional[int] = None
    subscriptions: List[Dict[str, Any]] = []
    kyc_uploaded: Optional[bool] = None
    missing_documents: Optional[List[str]] = None

    model_config = ConfigDict(from_attributes=True, exclude_none=True)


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

class EmailVerificationSchema(BaseModel):
    """
    Schema to validate email verification token.
    """
    email: str
    reset_code: str

class UserRole(Enum):
    ADMIN = "Admin"
    REGULAR_USER = "RegularUser"
    CORPORATE_ADMIN = "CorporateAdmin"
    CORPORATE_USER = "CorporateUser"


class RegisterCorporateAdmin(BaseUser):
    company_name: str
    company_address: str
    industry: Optional[str] = None
    role: str = Field(default="CorporateAdmin", description="Role of the user, set to 'CorporateAdmin'")

class UpdatePasswordSchema(BaseModel):
    """
    Schema to validate updating password.
    """
    user_id: int
    old_password: str
    new_password: str

class TokenDataSchema(BaseModel):
    email: str
    user_id: int
    role_name: str
    permissions: Dict[str, Any]
    corporate_id: Optional[int] = None

class AllUsersResponseSchema(BaseUserDataSchema):
    """
    Schema to return all users, inheriting from BaseUserDataSchema.
    """
    subscription_type: Optional[str] = None
    corporate: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class PaymentMethodCreateSchema(BaseModel):
    method_name: PaymentMethodType
    address: str
    payment_details: str
    status: Optional[str] = "active"

class PaymentMethodSchema(BaseModel):
    id: int
    method_name: PaymentMethodType
    address: str
    payment_details: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CorporateUserCreateSchema(BaseModel):
    fname: str
    lname: str
    email: str

    model_config = ConfigDict(from_attributes=True)

class CorporateResetPasswordSchema(BaseModel):
    """
    Schema to validate resetting the password for corporate users with a reset code.
    Used for corporate users who have just been added by the corporate admin.
    """
    reset_code: str = Field(..., description="The reset code sent via email")
    new_password: str = Field(..., min_length=8, description="The new password to set")

class SubscriptionTypeSchema(BaseModel):
    id: int
    name: str
    amount: int
    duration_in_days: int
    features: list[str]
    page_limit: Optional[int]
    report_limit: Optional[int]
    upload_frequency: Optional[str]
    description: str
    is_corporate: bool
    is_active: bool
    is_recurring: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class all_corporate_response(CorporateDataSchema):
    """
    Schema to return all corporateobjects and their kyc documents, inheriting from CorporateDataSchema.
    """
    kyc_documents: list[str]

class BillingDetailsBase(BaseModel):
    billing_name: str = Field(..., json_schema_extra={"example": "John Doe"})
    corporate_id: Optional[int] = Field(None, json_schema_extra={"example": 123})
    user_id: Optional[int] = Field(None, json_schema_extra={"example": 456})
    street: str = Field(..., json_schema_extra={"example": "123 Main St"})
    city: str = Field(..., json_schema_extra={"example": "Nairobi"})
    state: Optional[str] = Field(None, json_schema_extra={"example": "Nairobi"})
    postal_code: Optional[str] = Field(None, json_schema_extra={"example": "00100"})
    country: str = Field(..., json_schema_extra={"example": "Kenya"})
    model_config = ConfigDict(from_attributes=True)

class BillingDetailsUpdate(BaseModel):
    """Schema for updating billing details."""
    billing_name: Optional[str] = Field(None, json_schema_extra={"example": "John Doe"})
    corporate_id: Optional[int] = Field(None, json_schema_extra={"example": 123})
    user_id: Optional[int] = Field(None, json_schema_extra={"example": 456})
    street: Optional[str] = Field(None, json_schema_extra={"example": "123 Main St"})
    city: Optional[str] = Field(None, json_schema_extra={"example": "Nairobi"})
    state: Optional[str] = Field(None, json_schema_extra={"example": "Nairobi"})
    postal_code: Optional[str] = Field(None, json_schema_extra={"example": "00100"})
    country: Optional[str] = Field(None, json_schema_extra={"example": "Kenya"})
    model_config = ConfigDict(from_attributes=True)


# class BillingDetailsUpdate(BaseModel):
#     """Schema for updating billing details."""
#     billing_name: Optional[str] = Field(..., json_schema_extra={"example": "John Doe"})
#     corporate_id: Optional[int] = Field(None, json_schema_extra={"example": 123})
#     user_id: Optional[int] = Field(None, json_schema_extra={"example": 456})
#     street: Optional[str] = Field(..., json_schema_extra={"example": "123 Main St"})
#     city: Optional[str] = Field(..., json_schema_extra={"example": "Nairobi"})
#     state: Optional[str] = Field(None, json_schema_extra={"example": "Nairobi"})
#     postal_code: Optional[str] = Field(None, json_schema_extra={"example": "00100"})
#     country: Optional[str] = Field(..., json_schema_extra={"example": "Kenya"})
#     model_config = ConfigDict(from_attributes=True)

class BillingDetailsCreate(BillingDetailsUpdate):
    """Schema for creating new billing details."""
    model_config = ConfigDict(from_attributes=True)

class BillingDetailsRead(BillingDetailsBase):
    """Schema for reading billing details."""
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class SubscriptionStatus(PyEnum):
    """
    Enum schema to represent the different subscription statuses.
    """
    ACTIVE = "active"
    INACTIVE = "inactive"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PENDING = "pending"


class SubscriptionSchema(BaseModel):
    id: int
    user_id: int
    corporate_id: Optional[int] = None
    subscription_type_id: int
    billing_details_id: Optional[int] = None
    start_date: datetime
    end_date: datetime
    status: SubscriptionStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


