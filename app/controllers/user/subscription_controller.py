import json
from typing import List
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
import logging
from typing import Optional

from ...schemas import SubscriptionSchema, SubscriptionTypeSchema, TokenDataSchema
from ...repositories.subscription_repository import SubscriptionRepo
from app.models.subscription import SubscriptionStatus

logger = logging.getLogger(__name__)

async def get_all_subscription_types(is_corporate: Optional[bool] = None) -> dict[str, List[SubscriptionTypeSchema]]:
    """
    Fetches all subscription types from the database.

    Returns:
        dict[str, List[SubscriptionTypeSchema]]: A dictionary containing a list of all subscription types.

    Raises:
        HTTPException: If there's an error fetching the subscription types.
    """
    try:
        subscription_types = await SubscriptionRepo.get_subscription_types(is_corporate=is_corporate)
        
        # Convert SQLAlchemy objects to Pydantic schema format
        subscription_types_data = []
        for subscription_type in subscription_types:
            # Convert the features field from a string to a list (assuming it's a JSON string)
            if isinstance(subscription_type.features, str):
                subscription_type.features = json.loads(subscription_type.features)
            
            subscription_types_data.append(SubscriptionTypeSchema.from_orm(subscription_type))
        
        return {"subscription_types": subscription_types_data}
    
    except SQLAlchemyError as e:
        # Log the specific database error
        logger.error(f"Database error while fetching subscription types: {str(e)}")
        raise HTTPException(status_code=500, detail="A database error occurred while fetching subscription types.")
    
    except Exception as e:
        # Log any other unexpected errors
        logger.error(f"Unexpected error while fetching subscription types: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred while fetching subscription types.")


async def get_active_subscriptions(current_user: TokenDataSchema, status: str):
    """
    Fetches active subscriptions for the user based on the provided status.
    """
    try:
        user_id = current_user.user_id
        # Validate the provided status
        valid_statuses = [status.value for status in SubscriptionStatus]
        if status and status not in valid_statuses:
            logger.error(f"Invalid subscription status provided: {status}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid subscription status provided. Accepted statuses are: {valid_statuses}"
            )
        subscriptions = await SubscriptionRepo.get_active_subscription(user_id=user_id, status=status)

        # Convert SQLAlchemy objects to Pydantic schema format
        subscriptions_data = []
        for subscription in subscriptions:
            subscriptions_data.append(SubscriptionSchema.from_orm(subscription))

        return {"subscriptions": subscriptions_data}
    
    except SQLAlchemyError as e:
        # Log the specific database error
        logger.error(f"Database error while fetching active subscriptions: {str(e)}")
        raise HTTPException(status_code=500, detail="A database error occurred while fetching active subscriptions.")
    
    except Exception as e:
        # Log any other unexpected errors
        logger.error(f"Unexpected error while fetching active subscriptions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while fetching active subscriptions: {str(e)}")

