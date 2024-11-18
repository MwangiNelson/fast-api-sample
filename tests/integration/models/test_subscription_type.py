# tests/integration/models/test_subscription_type.py
import json
import pytest

from app.models.subscription_type import SubscriptionType
from app.schemas import SubscriptionTypeEnum
from app.utils.config.subscription_type_config import get_default_amount, get_default_duration, get_is_recurring

@pytest.mark.asyncio(loop_scope='session')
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
        assert result.is_recurring == get_is_recurring(SubscriptionTypeEnum.FREE)  # New check for is_recurring
        assert result.intasend_plan_id is None  # By default, this should be None
        assert result.is_active is True

        # Try to fetch the same subscription type again to test the 'get' functionality of the method.
        existing_result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.FREE)

        # Ensure that the method returns the same object without creating a duplicate.
        assert existing_result.id == result.id  
        assert existing_result.name == result.name
        assert existing_result.amount == result.amount
        assert existing_result.duration_in_days == result.duration_in_days
        assert existing_result.is_recurring == result.is_recurring
        assert existing_result.intasend_plan_id == result.intasend_plan_id

        # Update IntaSend Plan ID for testing
        result.intasend_plan_id = "TEST_PLAN_ID"
        await session_instance.commit()

        # Fetch the subscription type again and ensure the plan ID is updated
        updated_result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.FREE)
        assert updated_result.intasend_plan_id == "TEST_PLAN_ID"

@pytest.mark.asyncio(loop_scope='session')
async def test_subscription_type_defaults(session, mocker):
    """
    Test that the default values for is_recurring and intasend_plan_id are correctly set.
    """
    async for session_instance in session:
        # Patch the `db` object
        mocker.patch('app.models.subscription_type.db.session', session_instance)

        # Create a SubscriptionType
        subscription_type = SubscriptionType(
            name="Test Plan",
            amount=100,
            duration_in_days=30,
            page_limit=10,
            report_limit=5,
            description="Test Plan Description",
            is_corporate=False,
            features=json.dumps(["Feature1", "Feature2"])
        )
        session_instance.add(subscription_type)
        await session_instance.commit()

        # Fetch the created subscription type
        fetched_subscription = await session_instance.get(SubscriptionType, subscription_type.id)

        # Assert defaults
        assert fetched_subscription.is_recurring is False
        assert fetched_subscription.intasend_plan_id is None


@pytest.mark.asyncio(loop_scope='session')
async def test_recurring_subscription_type(session, mocker):
    """
    Test that a recurring subscription type is correctly created.
    """
    async for session_instance in session:
        # Patch the `db` object
        mocker.patch('app.models.subscription_type.db.session', session_instance)

        # Create a recurring SubscriptionType
        subscription_type = SubscriptionType(
            name="Recurring Plan",
            amount=200,
            duration_in_days=30,
            page_limit=None,
            report_limit=None,
            description="Recurring Test Plan",
            is_corporate=False,
            features=json.dumps(["RecurringFeature1", "RecurringFeature2"]),
            is_recurring=True
        )
        session_instance.add(subscription_type)
        await session_instance.commit()

        # Fetch the created subscription type
        fetched_subscription = await session_instance.get(SubscriptionType, subscription_type.id)

        # Assert the is_recurring flag is set correctly
        assert fetched_subscription.is_recurring is True


@pytest.mark.asyncio(loop_scope='session')
async def test_get_or_create_recurring_plan(session, mocker):
    """
    Test the `get_or_create` method for a recurring plan.
    """
    async for session_instance in session:
        # Patch the `db` object
        mocker.patch('app.models.subscription_type.db.session', session_instance)

        # Use get_or_create for a recurring plan
        result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.PREMIUM)

        # Assert the attributes
        assert result.name == SubscriptionTypeEnum.PREMIUM.value
        assert result.is_recurring is True  # Assuming Premium is a recurring plan
        assert result.amount == get_default_amount(SubscriptionTypeEnum.PREMIUM)
        assert result.duration_in_days == get_default_duration(SubscriptionTypeEnum.PREMIUM)

        # Try fetching the same plan again
        existing_result = await SubscriptionType.get_or_create(session_instance, SubscriptionTypeEnum.PREMIUM)

        # Assert the same plan is returned
        assert existing_result.id == result.id
