from datetime import datetime, timedelta, timezone
from httpx import ASGITransport, AsyncClient
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from unittest import mock


from sqlalchemy import select, text
from app.main import app
from app.models.billing_detail import BillingDetails
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.wallet import Wallet
from app.repositories.subscription_repository import SubscriptionRepo
from app.models.subscription_type import SubscriptionType
from app.schemas import SubscriptionTypeEnum
from app.utils.seeders.role_seeder import seed_roles
from app.utils.seeders.subscription_type_seeder import seed_subscription_types
# from tests.integration.test_utils import seed_subscription_types
from app.config import db
from app.helpers.logging_config import get_logger
from tests.integration.test_utils import create_admin_locally, seed_corporate_and_user, seed_roles_locally


logger = get_logger(__name__)


@pytest.mark.asyncio(loop_scope="session")
@pytest.mark.parametrize("role_name, corporate, expected_message, override_fixture", [
    ("RegularUser", False, "Free subscription activated successfully.", "override_get_current_user_regular_user"),
])
async def test_create_subscription_with_payment_free_subscription(
    request, mocker, create_user, session, role_name, corporate, expected_message, override_fixture, create_corporate
):
    # Dynamically get the fixture based on `override_fixture` parameter
    override_get_current_user = request.getfixturevalue(override_fixture)
    
    async for session_instance in session:
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM transactions"))
        await session_instance.commit()
        
        # Seed the necessary subscription types and roles in the test database
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles(session_instance)

        name = "free"
        # Retrieve the "free" subscription type
        free_subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=name)
        )
        free_subscription_type = free_subscription_type.scalar_one_or_none()
        assert free_subscription_type is not None, "Free subscription type should be seeded."
        email=f"{role_name.lower()}_testuser@example.com"

        
        # Create a user using the parameterized role
        user_data = await create_user(
            session_instance,
            role_name=role_name,
            email=email,
            corporate=corporate if role_name == "CorporateAdmin" else False
        )

        # Mock the Subscription instance to be returned
        mock_subscription_instance = Subscription(
            id=free_subscription_type.id,
            user_id=user_data.get("id"),
            corporate_id=user_data.get("corporate_id") if corporate else None,
            subscription_type_id=free_subscription_type.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) + timedelta(days=3650),
            status="ACTIVE"
        )

        # Prepare mock patches for repository methods
        mocker.patch('app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id', return_value=free_subscription_type)
        mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.get_active_subscription', return_value=None)
        mock_create = mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.create', return_value=mock_subscription_instance)

        logger.debug("Making the request for user with role: %s", role_name)

        # Make the request using the actual ID of the "free" subscription type
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{free_subscription_type.id}/pay")
        # Assertions
        assert response.status_code == 200
        assert response.json()["message"] == expected_message

@pytest.mark.asyncio(loop_scope="session")
async def test_corporate_admin_subscription_restriction(
    override_get_current_user, mocker, create_user, session, create_corporate
):
    async for session_instance in session:
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM transactions"))
        await session_instance.commit()
        
        # Seed necessary data
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles(session_instance)

        # Retrieve the PAYG subscription type
        payg_subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name="corporate_payg")
        )
        payg_subscription_type = payg_subscription_type.scalar_one_or_none()
        assert payg_subscription_type, "corporate_payg subscription type should be seeded."

        # Set up a CorporateAdmin user
        corporate_id = await create_corporate(session_instance)
        user_data = await create_user(
            session_instance,
            role_name="CorporateAdmin",
            email="corporate_admin_testuser@example.com",
            corporate_id=corporate_id,
            corporate=True
        )

        # Mock repo methods
        mocker.patch('app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id', return_value=payg_subscription_type)
        mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.get_active_subscription', return_value=None)
        mock_create = mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.create')

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{payg_subscription_type.id}/pay")
        # Assertions
        assert response.status_code == 400
        assert response.json()["message"] == "PAYG subscription not supported here."


@pytest.mark.asyncio(loop_scope="session")
@pytest.mark.parametrize(
    "billing_exists, role_name, corporate, subscription_name, expected_status, expected_message, override_fixture",
    [
        (False, "RegularUser", False, "basic", 404, "Billing details are required to subscribe.", "override_get_current_user_regular_user"),
        (True, "CorporateAdmin", True, "corporate_payg", 400, "PAYG subscription not supported here.", "override_get_current_user")
    ]
)
async def test_create_subscription_with_payment_errors(
    request, mocker, create_user, session, create_corporate,
    billing_exists, role_name, corporate, subscription_name, expected_status, expected_message, override_fixture
):
    # Dynamically get the fixture based on `override_fixture` parameter
    override_get_current_user = request.getfixturevalue(override_fixture)
    
    async for session_instance in session:
        # Cleanup subscriptions and transactions
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM transactions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.commit()

        # Seed necessary data
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles(session_instance)

        # Retrieve the specified subscription type
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=subscription_name)
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, f"{subscription_name} subscription type should be seeded."

        # Create user and optionally a corporate entity
        corporate_id = await create_corporate(session_instance) if corporate else None
        user_data = await create_user(
            session_instance,
            role_name=role_name,
            email=f"{role_name.lower()}_testuser@example.com",
            corporate=corporate,
            corporate_id=corporate_id
        )

        # Conditionally create billing details based on parameter
        billing_details = None
        if billing_exists:
            billing_details = BillingDetails(
                user_id=user_data["id"] if user_data.get("id") else 1,  # Use id=1 if only one entry exists
                billing_name="Test Billing",
                street="123 Test St",
                city="Test City",
                state="Test State",
                postal_code="12345",
                country="Test Country"
            )
            session_instance.add(billing_details)
            await session_instance.commit()

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.subscription_repository.SubscriptionRepo.get_active_subscription", return_value=None)
        mocker.patch("app.repositories.subscription_repository.SubscriptionRepo.create")
        
        mocker.patch(
            "app.repositories.billing_repository.BillingRepo.get_by_user_id",
            return_value=None
        )

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        logger.debug(f"Response: {response.json()}")

        # Assertions
        assert response.status_code == expected_status
        assert response.json()["message"] == expected_message


@pytest.mark.asyncio(loop_scope="session")
async def test_create_subscription_with_successful_payment_initiation(
    override_get_current_user_regular_user, mocker, create_user, session
):
    """
    Test that a RegularUser can successfully initiate a payment for a premium subscription.
    """
    async for session_instance in session:
        # Clear previous records in test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM transactions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.execute(text("DELETE FROM wallets"))
        await session_instance.commit()

        # Seed subscription types and roles
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles(session_instance)

        # Retrieve the premium subscription type
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name="premium")
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, "Premium subscription type should be seeded."

        # Use the same ID as in the override fixture for user creation
        user_data = await create_user(
            session_instance,
            role_name="RegularUser",
            email="regular@gmail.com",  # Consistent with fixture
            corporate=False
        )

        # Create billing details for the user
        billing_details = BillingDetails(
            user_id=1,  
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(billing_details)
        await session_instance.commit()

        # Create a wallet for the user
        wallet = Wallet(
            user_id=1,
            currency="KES",
            balance=0
        )
        session_instance.add(wallet)
        await session_instance.commit()

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.subscription_repository.SubscriptionRepo.get_active_subscription", return_value=None)
        # subscription_instance = Subscription(
        #     id=1, 
        #     user_id=1,
        #     subscription_type_id=subscription_type.id,
        #     start_date=datetime.now(timezone.utc),
        #     end_date=datetime.now(timezone.utc) + timedelta(days=365),
        #     status=SubscriptionStatus.PENDING.value
        # )
        # session_instance.add(subscription_instance)
        # await session_instance.commit()
        # Mock BillingRepo to return existing billing details
        mocker.patch(
            "app.repositories.billing_repository.BillingRepo.get_by_user_id",
            return_value=billing_details
        )
        

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        response_json = response.json()
        logger.debug(f"Response: {response_json}")

        # Assertions
        assert response.status_code == 200
        assert response_json["message"] == "Payment initiated successfully."
        assert "data" in response_json and "payment_data" in response_json["data"]
        assert "https://sandbox.intasend.com/checkout/" in response_json["data"]["payment_data"]

        # Verify the subscription was created with a PENDING status
        created_subscription = await session_instance.execute(
            select(Subscription).filter_by(user_id=1, subscription_type_id=subscription_type.id)
        )
        # Fetch the first row or all rows if needed
        rows = created_subscription.fetchall()
        
        # Check if any row exists
        assert rows, "Subscription should be created in the database."
        
        # Validate the status of the first subscription
        subscription = rows[0][0]
        logger.debug(f"Subscription: {subscription}")
        assert created_subscription is not None, "Subscription should be created in the database."
        assert subscription.status == SubscriptionStatus.PENDING, "Subscription should be in PENDING status after initiation."

@pytest.mark.asyncio(loop_scope="session")
async def test_missing_subscription_type(
    override_get_current_user_regular_user, mocker, session
):
    """
    Test that the system returns 404 when a non-existent subscription_type_id is provided.
    """
    async for session_instance in session:
        # Clear previous records in the test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM transactions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.execute(text("DELETE FROM wallets"))
        await session_instance.commit()

        # Use a non-existent subscription_type_id
        non_existent_subscription_type_id = 9999

        # Mock repository to simulate no subscription type found
        mocker.patch(
            "app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id",
            return_value=None
        )

        # Execute the subscription payment route with the non-existent subscription_type_id
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{non_existent_subscription_type_id}/pay")
        response_json = response.json()
        logger.debug(f"Response: {response_json}")

        # Assertions
        assert response.status_code == 404
        assert response_json["message"] == "Subscription type not found"

@pytest.mark.asyncio(loop_scope="session")
async def test_duplicate_subscription_activation(
    override_get_current_user_regular_user, mocker, create_user, session
):
    async for session_instance in session:
        # Clear test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.commit()

        # Seed subscription types
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)

        # Retrieve an example subscription type (e.g., "premium")
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=SubscriptionTypeEnum.PREMIUM.value)
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, "Premium subscription type should be seeded."

        # Create a user
        await seed_roles_locally(session_instance)
        user_data = await create_user(session_instance, role_name="RegularUser", email="test@example.com")

        # Create an active subscription for the user
        active_subscription = Subscription(
            user_id=1,
            subscription_type_id=subscription_type.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) + timedelta(days=365),
            status=SubscriptionStatus.ACTIVE.value
        )
        session_instance.add(active_subscription)
        await session_instance.commit()

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.subscription_repository.SubscriptionRepo.get_active_subscription", return_value=active_subscription)

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        response_json = response.json()

        # Assertions
        assert response.status_code == 400
        assert response_json["message"] == "You already have an active subscription of this type."

@pytest.mark.asyncio(loop_scope="session")
async def test_invalid_billing_information(
    override_get_current_user_regular_user, mocker, create_user, session
):
    async for session_instance in session:
        # Clear test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.commit()

        # Seed subscription types
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)

        # Retrieve a subscription type
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=SubscriptionTypeEnum.BASIC.value)
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, "Basic subscription type should be seeded."

        # Create a user
        user_data = await create_user(session_instance, role_name="RegularUser", email="test@example.com")

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.billing_repository.BillingRepo.get_by_user_id", return_value=None)

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        response_json = response.json()

        # Assertions
        assert response.status_code == 404
        assert response_json["message"] == "Billing details are required to subscribe."

@pytest.mark.asyncio(loop_scope="session")
async def test_invalid_billing_information(
    override_get_current_user_regular_user, mocker, create_user, session
):
    async for session_instance in session:
        # Clear test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.commit()

        # Seed subscription types
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)

        # Retrieve a subscription type
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=SubscriptionTypeEnum.BASIC.value)
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, "Basic subscription type should be seeded."

        # Create a user
        user_data = await create_user(session_instance, role_name="RegularUser", email="test@example.com")

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.billing_repository.BillingRepo.get_by_user_id", return_value=None)

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        response_json = response.json()

        # Assertions
        assert response.status_code == 404
        assert response_json["message"] == "Billing details are required to subscribe."

@pytest.mark.asyncio(loop_scope="session")
async def test_payment_gateway_failure(
    override_get_current_user_regular_user, mocker, create_user, session
):
    async for session_instance in session:
        # Clear test database
        await session_instance.execute(text("DELETE FROM subscriptions"))
        await session_instance.execute(text("DELETE FROM billing_details"))
        await session_instance.execute(text("DELETE FROM wallets"))
        await session_instance.commit()

        # Seed subscription types
        mocker.patch("app.utils.seeders.subscription_type_seeder.db.session", session_instance)
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)

        # Retrieve a subscription type
        subscription_type = await session_instance.execute(
            select(SubscriptionType).filter_by(name=SubscriptionTypeEnum.BASIC.value)
        )
        subscription_type = subscription_type.scalar_one_or_none()
        assert subscription_type, "Basic subscription type should be seeded."

        # Create a user
        user_data = await create_user(session_instance, role_name="RegularUser", email="test@example.com")

        # Create billing details for the user
        billing_details = BillingDetails(
            user_id=1,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(billing_details)
        await session_instance.commit()

        # Mock repository methods
        mocker.patch("app.repositories.subscription_type_repo.SubscriptionTypeRepo.get_by_id", return_value=subscription_type)
        mocker.patch("app.repositories.billing_repository.BillingRepo.get_by_user_id", return_value=billing_details)

        # Mock payment gateway failure
        mocker.patch("app.controllers.subscription.subscription_controller.initiate_payment", return_value=None)
        # mocker.patch("app.services.intasend_service.initiate_payment", return_value=None)

        # Execute the subscription payment route
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(f"/subscriptions/{subscription_type.id}/pay")
        response_json = response.json()

        # Assertions
        assert response.status_code == 500
        assert response_json["message"] == "Failed to initiate payment."
