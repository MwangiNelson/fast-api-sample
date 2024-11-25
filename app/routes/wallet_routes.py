from fastapi import APIRouter, Depends, HTTPException, status, Response
from app.controllers.subscription.wallet_controller import create_wallet_deposit, get_wallet_balance
from app.helpers import ApiResponse
from app.helpers.responses.wallet_responses import wallet_balance_response, wallet_deposit_success_response, wallet_deposit_invalid_amount_response, wallet_deposit_unexpected_error_response
from app.helpers.responses.common_responses import common_responses
from app.helpers.logging_config import get_logger
from app.repositories.auth_repository import get_current_user, role_permission_required
from app.schemas import ResponseSchema, TokenDataSchema

logger = get_logger(__name__)

router = APIRouter(prefix="/wallet", tags=["wallet"])

@router.post(
        "/deposit",
        response_model=ResponseSchema,
        responses={
        **wallet_deposit_success_response,
        **wallet_deposit_invalid_amount_response,
        **wallet_deposit_unexpected_error_response,
    },
        summary="Initiates a wallet deposit for the current user.",
        status_code=status.HTTP_200_OK
        )
@role_permission_required(["RegularUser", "CorporateAdmin"], "wallet", "deposit_funds_own")

async def deposit_to_wallet(response: Response, amount: float, current_user: TokenDataSchema = Depends(get_current_user)):
    """
    Route to initiate a wallet deposit for the current user.
    """
    try:
        payment_data = await create_wallet_deposit(current_user, amount)
        return ApiResponse.create_response(
            message="Wallet deposit initiated successfully.",
            status="success",
            data=payment_data
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while initiating wallet deposit.", status="error",data=None)
    

#wallet balance route

@router.get(
        "/balance",
        responses={
        **wallet_balance_response,
        **common_responses
    },
        response_model=ResponseSchema,
        summary="Fetches the current wallet balance for the current user.",
        status_code=status.HTTP_200_OK
        )
async def get_wallet_balance_route(response: Response, current_user: TokenDataSchema = Depends(get_current_user)):
    """
    Route to fetch the current wallet balance for the current user.
    """
    try:
        balance = await get_wallet_balance(current_user)
        return ApiResponse.create_response(
            message="Wallet balance fetched successfully.",
            status="success",
            data={"balance": balance}
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while fetching wallet balance.", status="error",data=None)