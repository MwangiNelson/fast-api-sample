import pytest
from sqlalchemy import text

from httpx import AsyncClient, ASGITransport

from app.main import app
from tests.integration.test_utils import  seed_user_with_unverified_email, seed_roles_locally, create_admin_locally, seed_subscription_types
from datetime import datetime, timezone

import logging

logger = logging.getLogger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_email_route(new_user_data, session, mocker):
    """
    Test the email verification route with a valid token.
    1. Seed the database with a user having an unverified email.
    2. Make a POST request to the verify email endpoint with the token.
    3. Validate the response status code and message.
    4. Ensure the user's email is verified successfully.
    5. Clean up: Delete the test user from the database after the test.
    """

    async for session_instance in session:
        # Seed the database with a user having an unverified email
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        user = await seed_user_with_unverified_email(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the verify email endpoint with the token
            json_payload = {
            "user_id": user.id,
            "reset_code": user.reset_code
            }
            response = await ac.post("/auth/verify-email", json=json_payload)
            # If verification fails, print the response JSON for debugging
            if response.status_code != 200:
                print("Error response:", response.json())

            # Assertions to validate that the verification was successful
            assert response.status_code == 200, f"Expected status 200, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure:     status: strmessage: strdata: dict | None = None 
            assert "status" in response_json, f"Expected 'status' key in response, got {response_json}"
            assert "message" in response_json, f"Expected 'message' key in response, got {response_json}"
            assert "data" in response_json, f"Expected 'data' key in response, got {response_json}"


            
            # assert the data is as expected
            assert response_json["status"] == "success"
            assert response_json["message"] == "Email verified successfully"
            assert response_json["data"] is None

            # Check that the response message indicates successful verification
            # assert response_json["data"]["message"] == "Email verified successfully."

        # Clean up: Delete the test user from the database after the test
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()

    
@pytest.mark.asyncio(loop_scope='session')
async def test_verify_email_route_invalid_token(session, mocker):
    """
    Test the email verification route with an invalid token.
    1. Seed the database with a user having an unverified email.
    2. Make a POST request to the verify email endpoint with an invalid token.
    3. Validate the response status code and message.
    4. Ensure the user's email is not verified.
    5. Clean up: Delete the test user from the database after the test.
    """
    logger.info("Starting test_verify_email_route_invalid_token")
    async for session_instance in session:
        # Seed the database with a user having an unverified email
        logger.info("Seeding subscription types")
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        logger.info("Seeding user with unverified email")
        user = await seed_user_with_unverified_email(session_instance)

        logger.info("User created with id: %s and email: %s and reset code: %s", user.id, user.email, user.reset_code)


        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)


        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the verify email endpoint with an invalid token
            json_payload = {
                "user_id": user.id,
                "reset_code": "788778"
            }
            logger.info("Making request to verify email with following payload: %s", json_payload)
            response = await ac.post("/auth/verify-email", json=json_payload)

            logger.info("Response from verify email: %s", response.json())

            # If verification fails, print the response JSON for debugging
            if response.status_code != 400:
                print("Error response:", response.json())

            # Assertions to validate that the verification failed with an invalid token
            assert response.status_code == 400, f"Expected status 400, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure
            assert "status" in response_json, f"Expected 'status' key in response, got {response_json}"
            assert "message" in response_json, f"Expected 'message' key in response, got {response_json}"
            assert "data" in response_json, f"Expected 'data' key in response, got {response_json}"

            # Check that the response message indicates an error with the verification
            assert response_json["status"] == "error"
            assert response_json["message"] == "Invalid verification code."
            assert response_json["data"] is None

        # Clean up: Delete the test user from the database after the test
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": user.email})
        await session_instance.commit()

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_email_route_user_not_found(session, mocker):
    """
    Test the email verification route with a user not found.
    1. Make a POST request to the verify email endpoint with a non-existent user ID.
    2. Validate the response status code and message.
    3. Ensure the user's email is not verified.
    """
    logger.info("Starting test_verify_email_route_user_not_found")
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the verify email endpoint with a non-existent user ID
            json_payload = {
                "user_id": 9999,
                "reset_code": "123456"
            }
            logger.info("Making request to verify email with following payload: %s", json_payload)
            response = await ac.post("/auth/verify-email", json=json_payload)

            logger.info("Response from verify email: %s", response.json())

            # If verification fails, print the response JSON for debugging
            if response.status_code != 404:
                print("Error response:", response.json())

            # Assertions to validate that the verification failed with a non-existent user
            assert response.status_code == 404, f"Expected status 404, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure
            assert "status" in response_json, f"Expected 'status' key in response, got {response_json}"
            assert "message" in response_json, f"Expected 'message' key in response, got {response_json}"
            assert "data" in response_json, f"Expected 'data' key in response, got {response_json}"

            # Check that the response message indicates an error with the verification
            assert response_json["status"] == "error"
            assert response_json["message"] == "User not found."
            assert response_json["data"] is None

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_email_route_unprocessable_entity(session, mocker):
    """
    Test the email verification route with unprocessable entity.
    1. Make a POST request to the verify email endpoint with an invalid payload.
    2. Validate the response status code and message.
    3. Ensure the user's email is not verified.
    """
    logger.info("Starting test_verify_email_route_unprocessable_entity")
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the verify email endpoint with an invalid payload
            json_payload = {
                "user_id": "invalid-user-id",
                "reset_code": "123456"
            }
            logger.info("Making request to verify email with following payload: %s", json_payload)
            response = await ac.post("/auth/verify-email", json=json_payload)

            logger.info("Response from verify email: %s", response.json())

            # If verification fails, print the response JSON for debugging
            if response.status_code != 422:
                print("Error response:", response.json())

            # Assertions to validate that the verification failed with an invalid payload
            assert response.status_code == 422, f"Expected status 422, got {response.status_code}"
            response_json = response.json()

            assert "detail" in response_json, f"Expected 'detail' key in response, got {response_json}"
            assert len(response_json["detail"]) == 1, f"Expected 1 detail item, got {len(response_json['detail'])}"
            detail = response_json["detail"][0]
            assert "type" in detail, f"Expected 'type' key in detail, got {detail}"
            assert "loc" in detail, f"Expected 'loc' key in detail, got {detail}"
            assert "msg" in detail, f"Expected 'msg' key in detail, got {detail}"
            assert "input" in detail, f"Expected 'input' key in detail, got {detail}"

            # Check that the response message indicates an error with the verification
            assert detail["type"] == "int_parsing" or detail["type"] == "string_type"
            assert detail["msg"] == "Input should be a valid integer, unable to parse string as an integer" or detail["msg"] == "Input should be a valid string"
            

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_email_route_user_already_verified(session, mocker):
    """
    Test the email verification route with a user already verified.
    1. Seed the database with a user having a verified email.
    2. Make a POST request to the verify email endpoint with the verified user.
    3. Validate the response status code and message.
    4. Ensure the user's email is not verified.
    5. Clean up: Delete the test user from the database after the test.
    """
    logger.info("Starting test_verify_email_route_user_already_verified")
    async for session_instance in session:
        # Seed the database with a user having a verified email
        logger.info("Seeding subscription types")
        await seed_subscription_types(session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        logger.info("Seeding user with verified email")
        user = await seed_user_with_unverified_email(session_instance, verified=True)

        logger.info("User created with id: %s and email: %s and reset code: %s", user.id, user.email, user.reset_code)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the verify email endpoint with the verified user
            json_payload = {
                "user_id": user.id,
                "reset_code": user.reset_code
            }
            logger.info("Making request to verify email with following payload: %s", json_payload)
            response = await ac.post("/auth/verify-email", json=json_payload)

            logger.info("Response from verify email: %s", response.json())

            # If verification fails, print the response JSON for debugging
            if response.status_code != 400:
                print("Error response:", response.json())

            # Assertions to validate that the verification failed with an already verified user
            assert response.status_code == 400, f"Expected status 400, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure
            assert "status" in response_json, f"Expected 'status' key in response, got {response_json}"
            assert "message" in response_json, f"Expected 'message' key in response, got {response_json}"
            assert "data" in response_json, f"Expected 'data' key in response, got {response_json}"

            # Check that the response message indicates an error with the verification
            assert response_json["status"] == "error"
            assert response_json["message"] == "User already verified."
            assert response_json["data"] is None

        # Clean up: Delete the test user from the database after the test
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": user.email})
        await session_instance.commit()
