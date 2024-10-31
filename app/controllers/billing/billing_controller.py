from fastapi import Response, status, APIRouter
from ...schemas import ResponseSchema, BillingDetailsCreate, TokenDataSchema
from ...models import BillingDetails
from ...config import db
from app.helpers.logging_config import get_logger
from app.repositories.billing_repository import BillingRepo


async def create_billing(billing: BillingDetailsCreate, current_user: TokenDataSchema):
    """Create a new billing account

    Args:
        billing (BillingSchema): Billing details

    Returns:
        BillingDetails: The newly created billing account
    """
    #get current user role
    user_role = current_user.role
    if user_role == ' CorporateAdmin':
        #get corporate id and set user id to None
        corporate_id = current_user.corporate_id
        user_id = None
    else:
        corporate_id = None
        user_id = current_user.user_id
    billing = await BillingRepo.create(
        billing_name=billing.billing_name,
        corporate_id=corporate_id,
        user_id=user_id,
        street=billing.street,
        city=billing.city,
        state=billing.state,
        postal_code=billing.postal_code,
        country=billing.country
    )
    return billing
