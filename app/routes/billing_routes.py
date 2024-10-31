from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger
from fastapi import APIRouter, HTTPException, Response, status, Depends
from ..schemas import ResponseSchema, BillingDetailsCreate, TokenDataSchema
from ..models import BillingDetails
from ..config import db
from ..repositories.auth_repository import JWTBearer
from ..controllers.billing.billing_controller import create_billing
from app.repositories.auth_repository import get_current_user


router = APIRouter()
logger = get_logger(__name__)


router = APIRouter(prefix='/billing', tags=['Billing'])


@router.post('/billing', response_model=ResponseSchema, responses= update_password_responses, dependencies=[Depends(JWTBearer())])
async def create_billing_route(billing: BillingDetailsCreate,current_user: TokenDataSchema = Depends(get_current_user)):
    """Create a new billing account

    Args:
        billing (BillingSchema): Billing details

    Returns:
        ResponseSchema: Response message
    """

    try:
        #call the billing create from the controller
        billing = await create_billing(billing, current_user)
        
        return ApiResponse.create_response(data=billing, message="Billing account created successfully")
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating the billing account.")

        