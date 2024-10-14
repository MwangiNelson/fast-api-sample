from datetime import datetime
from unittest.mock import AsyncMock
from app.models.billing_detail import BillingDetails, BillingStatus
from app.models.payment_methods import PaymentMethod, PaymentMethodStatus, PaymentMethodType
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.wallet import Wallet
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException
from sqlalchemy.sql import text
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, insert_mock_admin_user, seed_roles_locally, seed_subscription_types,seed_corporate_and_user, seed_roles, seed_billing,seed_wallet
import logging
from app.helpers.logging_config import get_logger
from app.main import app
from app.models.corporate import Corporate
from app.models.kyc_document import DocumentType, KycDocument
from app.repositories.corporate_repository import CorporateRepo
from app.utils.seeders.role_seeder import seed_roles

logger = logging.getLogger(__name__)



@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_success(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]  # Retrieve the corporate ID
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_not_found(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate that does not exist.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = '123456'  # Non-existent corporate ID
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"].startswith("Corporate with id")
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_no_admin_user(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Test deleting a corporate with no admin user in the database.
    this should return a 403 error
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            response_json = response.json()
            assert response_json["detail"] == "Admin privileges required"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_internal_server_error(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate with a server error.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        try:
            # Mock the delete_corporate function to raise an exception
            mocker.patch(
                'app.controllers.admin.admin_controller.CorporateRepo.get_by_id',
                side_effect=Exception("An error occurred while deleting corporate")
                )
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"] == "An error occurred while deleting corporate"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()



@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_success(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that a corporate entity is successfully deleted, including all related entities.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)

        # Create corporate and related entities (e.g., users, KYC docs, subscriptions)
        corporate_id = await create_corporate(session_instance)
        
        # Create a user related to the corporate
        user_data = await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Fetch the user ID from the database
        user_query = text("SELECT id FROM users WHERE corporate_id = :corporate_id")
        result = await session_instance.execute(user_query, {"corporate_id": corporate_id})
        user_id = result.scalar()

        assert user_id is not None, "User ID should exist for the created corporate."

        kyc_doc = KycDocument(
            corporate_id=corporate_id, 
            document_type=DocumentType.CERTIFICATE_OF_INCORPORATION, 
            file_path="dummy_path", 
            status="pending", 
            uploaded_by_user_id=user_id
        )
        session_instance.add(kyc_doc)

        payment_method = PaymentMethod(
            corporate_id=corporate_id,
            address="123 Corporate Blvd",
            method_name=PaymentMethodType.VISA,
            payment_details="4111 1111 1111 1111",
            status=PaymentMethodStatus.ACTIVE
        )
        session_instance.add(payment_method)

        wallet = Wallet(
            corporate_id=corporate_id,
            currency="USD",
            balance=1000
        )
        session_instance.add(wallet)

        billing = BillingDetails(
            corporate_id=corporate_id,
            billing_name="Corporate Billing",
            billing_address="123 Corporate Billing Lane",
            status=BillingStatus.ACTIVE
        )
        session_instance.add(billing)

        await session_instance.commit()

        billing_query = text("SELECT id FROM billing_details WHERE corporate_id = :corporate_id")
        result = await session_instance.execute(billing_query, {"corporate_id": corporate_id})
        billing_id = result.scalar()

        assert billing_id is not None, "Billing ID should be generated after inserting billing details."

        subscription_type_query = text("SELECT id FROM subscription_types WHERE name = :name")
        result = await session_instance.execute(subscription_type_query, {"name": "PREMIUM"})
        subscription_type_id = result.scalar()

        assert subscription_type_id is not None, "Subscription type 'PREMIUM' should exist in the database."

        subscription = Subscription(
            corporate_id=corporate_id,
            user_id=None,
            subscription_type_id=subscription_type_id,
            billing_details_id=billing_id,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            status=SubscriptionStatus.ACTIVE
        )
        session_instance.add(subscription)

        # Commit the changes
        logger.info("Committing the session")
        await session_instance.commit()
        

        # Verify the corporate and all related entities exist before deletion
        result = await session_instance.execute(text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "Corporate should exist before deletion"

        result = await session_instance.execute(text("SELECT * FROM billing_details WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "Billing details should exist before deletion"

        result = await session_instance.execute(text("SELECT * FROM wallets WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "Wallet details should exist before deletion"

        result = await session_instance.execute(text("SELECT * FROM payment_methods WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "Payment methods should exist before deletion"

        result = await session_instance.execute(text("SELECT * FROM kyc_documents WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "KYC Document should exist before deletion"

        result = await session_instance.execute(text("SELECT * FROM subscriptions WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is not None, "Subscription should exist before deletion"

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete(f"/admin/corporates/{corporate_id}")

        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        assert response.json()["message"] == "Corporate deleted successfully"

        # Verify that the corporate and related entities are removed from the database
        result = await session_instance.execute(text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Corporate should be deleted"

        result = await session_instance.execute(text("SELECT * FROM billing_details WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Billing details should be deleted"

        result = await session_instance.execute(text("SELECT * FROM wallets WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Wallet details should be deleted"

        result = await session_instance.execute(text("SELECT * FROM payment_methods WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Payment methods should be deleted"

        result = await session_instance.execute(text("SELECT * FROM kyc_documents WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Related KYC documents should be deleted"

        result = await session_instance.execute(text("SELECT * FROM subscriptions WHERE corporate_id = :corporate_id"), {"corporate_id": corporate_id})
        assert result.fetchone() is None, "Related subscriptions should be deleted"