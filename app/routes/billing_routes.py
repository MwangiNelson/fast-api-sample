from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger
from fastapi import APIRouter, HTTPException, Response, status, Depends
from ..schemas import ResponseSchema, BillingDetailsCreate, TokenDataSchema
from ..config import db
from ..repositories.auth_repository import JWTBearer
from ..controllers.billing.billing_controller import create_billing
from app.repositories.auth_repository import get_current_user
from app.helpers.responses.common_responses import common_responses
from ..helpers.responses.billing_response import create_biling_response


router = APIRouter()
logger = get_logger(__name__)


router = APIRouter(prefix='/billing', tags=['Billing'])


@router.post('/billing', response_model=ResponseSchema, responses=create_biling_response, dependencies=[Depends(JWTBearer())])
async def create_billing_route(billing: BillingDetailsCreate, current_user: TokenDataSchema = Depends(get_current_user)):
    """Create a new billing account

    Args:
        billing (BillingSchema): Billing details

    Returns:
        ResponseSchema: Response message
    """

    try:
        # Call the billing create from the controller
        billing = await create_billing(billing, current_user)
        
        # Return response with status as a string
        return ApiResponse.create_response(data=billing, message="Billing account created successfully", status=str(status.HTTP_200_OK))
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating the billing account.")
    