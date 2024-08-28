from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class BaseUser(BaseModel):
    fname: str
    lname: str
    email: str
    password: str
    subscriptions_id: Optional[int] = None

class CorporateUser(BaseUser):
    corporate_id: int
    role_id: int

class RegisterRegularUser(BaseUser):
    pass

class RegisterCorporateUser(CorporateUser):
    pass

class RegisterCorporate(BaseModel):
    name: str
    email: str
    password: str
    corporate_id: int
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

    model_config = ConfigDict(from_attributes=True)