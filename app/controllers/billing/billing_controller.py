from fastapi import Response, status, APIRouter
from ...schemas import ResponseSchema, BillingDetailsCreate, TokenDataSchema
from ...models.billing_detail import BillingDetails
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
    user_role = current_user.role_name
    if user_role == ' CorporateAdmin':
        #get corporate id and set user id to None
        corporate_id = current_user.corporate_id
        user_id = None
    else:
        corporate_id = None
        user_id = current_user.user_id

    billing_obj = BillingDetails(
        billing_name=billing.billing_name,
        corporate_id=corporate_id,
        user_id=user_id,
        street=billing.street,
        city=billing.city,
        state=billing.state,
        postal_code=billing.postal_code,
        country=billing.country
    )

        
    await BillingRepo.create(billing_obj)

    # return dict representation of the billing object
    return {
        "billing_name": billing_obj.billing_name,
        "street": billing_obj.street,
        "city": billing_obj.city,
        "state": billing_obj.state,
        "postal_code": billing_obj.postal_code,
        "country": billing_obj.country
    }
