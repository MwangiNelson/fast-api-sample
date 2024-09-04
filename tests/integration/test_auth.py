import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, create_admin_locally

@pytest.mark.asyncio
async def test_register_route(new_user_data, session, mocker):
    # Access the session instance correctly from the async generator
    async for session_instance in session:
        # Clean up: delete the user before creating to ensure no conflict
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()

        # Seed roles and admin locally for this test
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)

        # Mock the correct session usage
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Use AsyncClient for async testing
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/register", json=new_user_data)

            # Print or log the response JSON to see the error details if any
            if response.status_code != 201:
                print("Error response:", response.json())  # Debugging line

            # Assertions to validate the response
            assert response.status_code == 201, f"Expected status 201, got {response.status_code}"
            response_json = response.json()

            # Check if 'data' is in the response and contains the email
            assert "data" in response_json, f"Expected 'data' key in the response, got {response_json}"
            assert response_json["data"] is not None, "Expected 'data' to be non-null."
            assert "email" in response_json["data"], f"Expected 'email' key in 'data', got {response_json['data']}"

            # Validate the email
            assert response_json["data"]["email"] == new_user_data["email"]

        # Clean up after the test
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()
