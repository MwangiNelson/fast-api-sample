from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.corporate import Corporate
from app.schemas import CorporateDataSchema, TokenDataSchema
from app.repositories.user_repository import UserRepo
from app.repositories.corporate_repository import CorporateRepo
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

async def get_corporate_profile(current_user: TokenDataSchema) -> CorporateDataSchema:
    """
    Retrieves the basic corporate profile based on the current logged-in corporate admin.
    
    Args:
        current_user (TokenDataSchema): The current authenticated user's information.

    Returns:
        CorporateDataSchema: Corporate profile details.
    """
    try:
        # Fetch the user details based on the user_id from the current_user token
        logger.debug(f"Fetching user profile for user {current_user.user_id}")
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            logger.error(f"User not found for user ID {current_user.user_id}")
            raise HTTPException(status_code=404, detail="User not found.")
        
        # Fetch the corporate details using the corporate_id from the user record
        logger.debug(f"Fetching corporate profile for user {user.id}, the corporate ID is {user.corporate_id}")
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate not found.")
        
        # Prepare and return the corporate profile data
        return CorporateDataSchema(
            id=corporate.id,
            company_name=corporate.corporate_name,
            company_address=corporate.corporate_address,
            industry=corporate.industry,
            verification_status=corporate.verification_status,
            created_at=corporate.created_at,
            updated_at=corporate.updated_at
        )
    except HTTPException as e:
        logger.error(f"Error fetching corporate profile: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error fetching corporate profile: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while retrieving the corporate profile.")