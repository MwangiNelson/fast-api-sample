import logging

from app.utils.seeders.role_seeder import seed_roles

from httpx import ASGITransport

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

import uuid
import pytest
from unittest.mock import patch
from httpx import AsyncClient
from fastapi import FastAPI
from app.main import app

@pytest.mark.asyncio(loop_scope='session')
@pytest.mark.parametrize("role_name, corporate, expected_role_name", [
    ("CorporateAdmin", True, "CorporateAdmin"),
    ("Admin", False, "Admin"),
    ("CorporateUser", True, "CorporateUser"),
    ("RegularUser", False, "RegularUser"),
])
async def test_login_successful(session, create_user, create_corporate, mocker, role_name, corporate, expected_role_name):
    # Use the provided session directly
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        
        # Use a unique email for each test to prevent unique constraint issues
        email = f"{role_name.lower()}_" + str(uuid.uuid4()) + "@example.com"

        try:
            corporate_id = None
            if corporate:
                corporate_id = await create_corporate(session_instance)

            # Create a user using the fixture function
            new_user = await create_user(session_instance, role_name=role_name, email=email, corporate=corporate, corporate_id=corporate_id)

            # Perform login request
            login_data = {
                "email": new_user["email"],
                "password": "password123"
            }

            # Mock the session instance correctly to avoid conflicts in the user repository
            mocker.patch('app.repositories.user_repository.db.session', session_instance)

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/auth/login", json=login_data)

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()

            # Assert response structure
            assert "status" in response_json, "Missing 'status' in response"
            assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"

            assert "message" in response_json, "Missing 'message' in response"
            assert response_json["message"] == "Login successful", f"Expected 'Login successful', got {response_json['message']}"

            assert "data" in response_json, "Missing 'data' in response"
            data = response_json["data"]

            # Assert data structure
            assert "token" in data, "Expected token in response data."
            assert isinstance(data["token"], str), "Token should be a string"

            assert "user_role" in data, "Expected 'user_role' in response data."
            assert data["user_role"] == expected_role_name, (
                f"Expected '{expected_role_name}', got {data['user_role']}"
            )

            # Corporate ID assertions
            if corporate:
                assert "corporate_id" in data, "Expected 'corporate_id' in response data for a corporate user."
                assert data["corporate_id"] == corporate_id, (
                    f"Expected corporate_id {corporate_id}, got {data['corporate_id']}"
                )
            else:
                assert "corporate_id" not in data, "Unexpected 'corporate_id' in response data for a non-corporate user."

            # Assert subscriptions - we know there are no subscriptions in this setup
            assert "subscriptions" in data, "Expected 'subscriptions' in response data."
            assert isinstance(data["subscriptions"], list), "'subscriptions' should be a list."
            assert len(data["subscriptions"]) == 0, "Expected no subscriptions in response data."

            if role_name == "Admin":
                # Assert KYC-related fields - we know KYC is complete
                assert "kyc_uploaded" not in data, "Unexpected 'kyc_uploaded' in response data for an admin."

                assert "missing_documents" not in data, "Unexpected 'missing_documents' in response data for an admin."
            else:
                # Assert KYC-related fields - we know KYC is not complete and has missing documents
                assert "kyc_uploaded" in data, "Expected 'kyc_uploaded' in response data."
                assert data["kyc_uploaded"] is False, "Expected 'kyc_uploaded' to be False."

                assert "missing_documents" in data, "Expected 'missing_documents' in response data when KYC is incomplete."
                assert isinstance(data["missing_documents"], list), "'missing_documents' should be a list when KYC is incomplete."
                # Since we're simulating incomplete KYC, assert the presence of specific missing documents
                assert len(data["missing_documents"]) > 0, "Expected some missing documents when KYC is not uploaded."
                for doc in data["missing_documents"]:
                    assert isinstance(doc, str), "Each document in 'missing_documents' should be a string."

        finally:
            # Ensure session is closed properly
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
@pytest.mark.parametrize("role_name, corporate, expected_role_type", [
    ("CorporateAdmin", True, "individual"),  # Corporate Admin gets 'individual' verification
    ("CorporateUser", True, "corporate"),    # Corporate User stays 'corporate'
    ("RegularUser", False, "individual"),    # Regular user stays 'individual'
])
async def test_login_unverified_user(session, create_user, create_corporate, mocker, role_name, corporate, expected_role_type):
    # Use the provided session directly
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Use a unique email for each test to prevent unique constraint issues
        email = f"unverified_{role_name.lower()}_" + str(uuid.uuid4()) + "@example.com"

        try:
            corporate_id = None
            if corporate:
                corporate_id = await create_corporate(session_instance)

            # Create an unverified user using the fixture function
            new_user = await create_user(
                session_instance,
                role_name=role_name,
                email=email,
                corporate=corporate,
                corporate_id=corporate_id,
                verified=False  # Unverified user
            )

            # Perform login request for unverified user
            login_data = {
                "email": new_user["email"],
                "password": "password123"
            }

            # Mock the session instance correctly to avoid conflicts in the user repository
            mocker.patch('app.repositories.user_repository.db.session', session_instance)

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/auth/login", json=login_data)

            # Assertions
            assert response.status_code == 401, f"Expected 401, got {response.status_code}"
            response_json = response.json()

            # Validate the response structure and content
            assert "message" in response_json, "Expected 'message' field in response."
            assert response_json["message"] == "User account not verified.", (
                f"Expected 'User account not verified.', got {response_json['message']}"
            )

            assert "data" in response_json, "Expected 'data' field in response."
            logger.debug(response_json)
            data = response_json["data"]

            # Validate role type in response data (now 'type' instead of 'role_type')
            assert "type" in data, "Expected 'type' in response data."
            assert data["type"] == expected_role_type, (
                f"Expected type '{expected_role_type}', got '{data['type']}'"
            )
        finally:
            # Ensure session is closed properly
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
@pytest.mark.parametrize("role_name, corporate, expected_role_name", [
    ("CorporateAdmin", True, "CorporateAdmin"),
    ("Admin", False, "Admin"),
    ("CorporateUser", True, "CorporateUser"),
    ("RegularUser", False, "RegularUser"),
])
async def test_login_invalid_password(session, create_user, create_corporate, mocker, role_name, corporate, expected_role_name):
    # Use the provided session directly
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Use a unique email for each test to prevent unique constraint issues
        email = f"invalid_password_{role_name.lower()}_" + str(uuid.uuid4()) + "@example.com"

        try:
            corporate_id = None
            if corporate:
                corporate_id = await create_corporate(session_instance)

            # Create a verified user using the fixture function with a known valid password
            new_user = await create_user(session_instance, role_name=role_name, email=email, corporate=corporate, corporate_id=corporate_id, verified=True)

            # Attempt to login with an incorrect password
            login_data = {
                "email": new_user["email"],
                "password": "incorrectpassword"  # This passwrdis deliberately incorrect
            }

            # Mock the session instance correctly to avoid conflicts in the user repository
            mocker.patch('app.repositories.user_repository.db.session', session_instance)

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/auth/login", json=login_data)

            # Assertions
            assert response.status_code == 401, f"Expected 401, got {response.status_code}"
            response_json = response.json()
            assert response_json["message"] == "Invalid email or password.", f"Expected 'Invalid email or password.', got {response_json['message']}"

        finally:
            # Ensure session is closed properly
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
@pytest.mark.parametrize("role_name, corporate", [
    ("CorporateAdmin", True),
    ("Admin", False),
    ("CorporateUser", True),
    ("RegularUser", False),
])
async def test_login_user_not_found(session, mocker, role_name, corporate):
    # Use the provided session directly
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Test case: Attempt login with a non-existent user
        email = f"nonexistent_{role_name.lower()}_" + str(uuid.uuid4()) + "@example.com"
        login_data = {
            "email": email,
            "password": "password123"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User not found.", f"Expected 'User not found.', got {response_json['message']}"


@pytest.mark.asyncio(loop_scope='session')
@pytest.mark.parametrize("role_name, corporate", [
    ("CorporateAdmin", True),
    ("Admin", False),
    ("CorporateUser", True),
    ("RegularUser", False),
])
async def test_login_database_error(session, mocker, role_name, corporate):
    # Use the provided session directly
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Use a unique email for each test to prevent unique constraint issues
        email = f"error_{role_name.lower()}_" + str(uuid.uuid4()) + "@example.com"

        # Simulate a database error during login
        mocker.patch('app.repositories.user_repository.db.session', side_effect=Exception("Database error"))

        # Test case: Attempt to login, expecting a database error
        login_data = {
            "email": email,
            "password": "password123"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "An unexpected error occurred during login.", f"Expected 'An unexpected error occurred during login.', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_login_blocked_user(session, create_user, mocker):
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Create a blocked user
        new_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email="blocked_user_" + str(uuid.uuid4()) + "@example.com",
            is_blocked=True,
            verified=True
        )

        login_data = {"email": new_user["email"], "password": "password123"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        assert response.json()["message"] == "User account is blocked."
