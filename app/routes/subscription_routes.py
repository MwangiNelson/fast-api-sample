from fastapi import APIRouter, Depends, HTTPException, status, Body, Response
from app.helpers import ApiResponse
from app.repositories.auth_repository import get_current_user
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.schemas import SubscriptionRequest, TokenDataSchema
from app.services.intasend_service import initiate_payment, initiate_mpesa_payment

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

@router.post("/")
async def create_subscription_with_payment(
    response: Response,
    request: SubscriptionRequest,
    current_user = Depends(get_current_user),
):
    try:
        
        # Fetch amount and plan from DB
        subscription = await SubscriptionTypeRepo.get_by_id(request.subscription_type_id)
        amount = subscription.amount

        # TODO: Implement transaction creation logic in the repo
        # Create a PENDING transaction entry in the DB
        # transaction = await create_transaction(
        #     user_id=current_user.id,
        #     amount=amount,
        #     status="PENDING"
        # )

        # Initiate payment via IntaSend
        email = current_user.email
        payment_url = initiate_payment(email, amount)

        return ApiResponse.create_response(
            message="MPESA payment initiated successfully.",
            status="success",
            data={"payment_url": payment_url}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
