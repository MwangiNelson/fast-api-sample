from sqlalchemy.ext.asyncio import AsyncSession

from app.config import db
from app.models.subscription_type import SubscriptionType
from app.schemas import SubscriptionTypeEnum


async def seed_subscription_types(db: AsyncSession):
    """
    Seed the initial subscription types into the database if they do not already exist.

    This function ensures that the required subscription types (FREE, BASIC, PREMIUM, 
    CORPORATE_BASIC, CORPORATE_PREMIUM) are present in the database. If a subscription type 
    already exists, it is not duplicated.

    Args:
        db (AsyncSession): The database session used to execute queries.
    
    Behavior:
        - Checks if each subscription type exists; if not, it creates it.
        - Utilizes the `get_or_create` method from the `SubscriptionType` model, which handles 
          fetching existing records or creating new ones if necessary.
    
    Raises:
        - Any exceptions related to database operations should be handled by calling functions
          or by decorators that manage error handling.
    """
    # List of subscription types to seed into the database, can be expanded as needed in the schema
    subscription_types = [
        SubscriptionTypeEnum.FREE,              # Free subscription with limited access
        SubscriptionTypeEnum.BASIC,             # Basic subscription with moderate access
        SubscriptionTypeEnum.PREMIUM,           # Premium subscription with full access
        SubscriptionTypeEnum.CORPORATE_BASIC,   # Corporate Basic subscription
        SubscriptionTypeEnum.CORPORATE_PREMIUM, # Corporate Premium subscription
        SubscriptionTypeEnum.PAY_AS_YOU_GO,    # Pay-As-You-Go subscription
        SubscriptionTypeEnum.CORPORATE_PAYG,
    ]

    # Iterates over each type and ensure it exists in the database
    for type_enum in subscription_types:
        # Attempts to get the existing subscription type or create a new one if it doesn't exist
        await SubscriptionType.get_or_create(db, type_enum)
