from fastapi import Response, status, APIRouter
from ...schemas import ResponseSchema, BillingDetailsCreate
from ...models import BillingDetails
from ...config import db
from app.helpers.logging_config import get_logger
from app.repositories.auth_repository import JWTBearer


async def create_billing(billing: BillingDetailsCreate, response: Response):
    """Create a new billing account

    Args:
        billing (BillingSchema): Billing details

    Returns:
        ResponseSchema: Response message
    """

    try:
        #get current user id
        