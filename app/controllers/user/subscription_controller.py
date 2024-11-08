import json
from typing import List
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
import logging
from typing import Optional

from ...schemas import SubscriptionTypeSchema
from ...repositories.subscription_repository import SubscriptionRepo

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