# tests/integration/models/test_subscription_type.py
import pytest

from app.models.subscription_type import SubscriptionType
from app.schemas import SubscriptionTypeEnum
from app.utils.config.subscription_type_config import get_default_amount, get_default_duration, get_restrictions

@pytest.mark.asyncio
async def test_get_or_create(session, mocker):
    """
    Test the `get_or_create` method of the `SubscriptionType` model.

    This test checks that the `get_or_create` method correctly creates a new 
    subscription type if it does not exist, and retrieves the existing one 
    without creating duplicates when called again.

    Args:
        session: Pytest fixture that provides a database session.
        mocker: Pytest-mock fixture used to patch objects during tests.
    """
    async for session_instance in session:
        # Patch the `db` object used in the SubscriptionType model to ensure it uses the test session.
        mocker.patch('app.models.subscription_type.db.session', session_instance)

        # Test get_or_create method with SubscriptionTypeEnum.FREE
        result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.FREE)

        # Assert the subscription type was created with the correct attributes.
        assert result.name == SubscriptionTypeEnum.FREE.value
        assert result.amount == get_default_amount(SubscriptionTypeEnum.FREE)
        assert result.duration_in_days == get_default_duration(SubscriptionTypeEnum.FREE)
        assert result.restriction_statement == get_restrictions(SubscriptionTypeEnum.FREE)
        assert result.is_active is True

        # Try to fetch the same subscription type again to test the 'get' functionality of the method.
        existing_result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.FREE)

        # Ensure that the method returns the same object without creating a duplicate.
        assert existing_result.id == result.id  
        assert existing_result.name == result.name
        assert existing_result.amount == result.amount
        assert existing_result.duration_in_days == result.duration_in_days
        assert existing_result.restriction_statement == result.restriction_statement


# @pytest.mark.asyncio
# async def test_get_or_create_invalid_enum(session, mocker):
#     # Patch the `db` object used in `subscription_type.py`
#     mocker.patch('app.models.subscription_type.db', session)

#     # Attempt to create a subscription type with an invalid enum value
#     with pytest.raises(ValueError):
#         await SubscriptionType.get_or_create(session, "INVALID_ENUM")
