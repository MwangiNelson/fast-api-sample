# tests/integration/utils/test_subscription_seeder.py
import pytest
from sqlalchemy import select

from app.utils.seeders.subscription_type_seeder import seed_subscription_types
from app.models.subscription_type import SubscriptionType
from app.schemas import SubscriptionTypeEnum


@pytest.mark.asyncio(loop_scope='session')
async def test_seed_subscription_types_idempotency(session, mocker):
    """
    Test that the seeding function is idempotent and does not create duplicates.
    
    This test ensures that running the seed function multiple times does not lead to duplicate 
    entries in the database. This is crucial to prevent redundancy and maintain data integrity.
    
    Args:
        session: Pytest fixture that provides a database session, defined in conftest.
        mocker: Pytest-mock fixture used to patch objects during tests.
    """
    # First call to seeder
    async for session_instance in session:
        # Mock the database session used in the seeder function to ensure it uses the test session
        mocker.patch('app.utils.seeders.subscription_type_seeder.db.session', session_instance)
        # Run the seeder function to insert subscription types
        await seed_subscription_types(session_instance)

    # Second call to seeder in a separate context to test idempotency
    async for session_instance in session:
        # Patch the session again to make sure the seeder uses the correct session
        mocker.patch('app.utils.seeders.subscription_type_seeder.db.session', session_instance)
        # Run the seeder function again to see if duplicates are created
        await seed_subscription_types(session_instance)

    # Fetch the seeded subscription types from the database
    async for session_instance in session:
        # Execute a query to retrieve all subscription types from the database
        result = await session_instance.execute(select(SubscriptionType))
        seeded_types = result.scalars().all()

        # Verify that no duplicates were created by checking the count of unique types
        assert len(seeded_types) == 3


@pytest.mark.asyncio(loop_scope='session')
async def test_seed_subscription_types(session, mocker):
    """
    Test that the seeding function inserts the correct subscription types.
    
    This test ensures that the seeder function correctly inserts the predefined subscription 
    types (FREE, BASIC, PREMIUM) into the database, and verifies that these types are present.
    
    Args:
        session: Pytest fixture that provides a database session, defined in conftest.
        mocker: Pytest-mock fixture used to patch objects during tests.
    """
    async for session in session:
        # Mock the session to ensure the seeder uses the test session instance
        mocker.patch('app.utils.seeders.subscription_type_seeder.db.session', session)
        # Run the seeder function to insert the subscription types
        await seed_subscription_types(session)

        # Query the database to fetch all subscription types
        result = await session.execute(select(SubscriptionType))
        seeded_types = result.scalars().all()

        # Verify the correct number of subscription types were seeded
        assert len(seeded_types) == 6
        seeded_names = [stype.name for stype in seeded_types]
        # Check that each expected subscription type name is present in the results
        assert SubscriptionTypeEnum.FREE.value in seeded_names
        assert SubscriptionTypeEnum.BASIC.value in seeded_names
        assert SubscriptionTypeEnum.PREMIUM.value in seeded_names
        assert SubscriptionTypeEnum.CORPORATE_BASIC.value in seeded_names
        assert SubscriptionTypeEnum.CORPORATE_PREMIUM.value in seeded_names
        assert SubscriptionTypeEnum.PAY_AS_YOU_GO.value in seeded_names
