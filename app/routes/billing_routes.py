from app.helpers.logging_config import get_logger
from fastapi import APIRouter, Response, status, Depends
from ..schemas import ResponseSchema, BillingDetailsCreate
from ..models import BillingDetails
from ..config import db
from ..repositories.auth_repository import JWTBearer


router = APIRouter()
logger = get_logger(__name__)


router = APIRouter(prefix='/billing', tags=['Billing'])


@router.post('/billing', response_model=ResponseSchema, responses= update_password_responses, dependencies=[Depends(JWTBearer())])
async def create_billing(billing: BillingDetailsCreate, response: Response):
    """Create a new billing account

    Args:
        billing (BillingSchema): Billing details

    Returns:
        ResponseSchema: Response message
    """

    try:
        #call the billing create from the controller
        