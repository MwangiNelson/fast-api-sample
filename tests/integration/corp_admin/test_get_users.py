from datetime import datetime
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from collections import namedtuple

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_success(override_get_current_user, mocker, session):
    """
    Test fetching corporate users for a corporate admin.
    """
    async for session_instance in session:
        # Mock the database session globally
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Create a mock user object to be returned by get_by_id with a valid corporate_id
        mock_corporate_admin_user = mocker.Mock()
        mock_corporate_admin_user.id = 12345
        mock_corporate_admin_user.fname = "Admin"
        mock_corporate_admin_user.lname = "Corporate"
        mock_corporate_admin_user.email = "admin@corporate.com"
        mock_corporate_admin_user.verified = True
        mock_corporate_admin_user.corporate_id = 1

        # Mock UserRepo.get_by_id to return this corporate admin user specifically for this test
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_corporate_admin_user
        )

        # Create a mock class or use namedtuple to represent the user
        MockUser = namedtuple('MockUser', ['id', 'fname', 'lname', 'email', 'verified', 'role', 'corporate_id', 'created_at', 'updated_at'])
        # Create a mock role class
        MockRole = namedtuple('MockRole', ['role_name'])
        # Define a mock user list
        current_time = datetime.now()
        mock_users = [
            MockUser(
                id=1,
                fname='John',
                lname='Doe',
                email='john.doe@example.com',
                verified=True,
                role=MockRole(role_name="CorporateUser"),
                corporate_id=1,
                created_at=current_time,
                updated_at=current_time
            ),
            MockUser(
                id=2,
                fname='Jane',
                lname='Smith',
                email='jane.smith@example.com',
                verified=False,
                role=MockRole(role_name="CorporateUser"),
                corporate_id=1,
                created_at=current_time,
                updated_at=current_time
            )
        ]

        # Mock UserRepo.get_corporate_users to return the list of mock user objects
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_corporate_users', 
            return_value=mock_users
        )


        try:
            # Perform the request to fetch the corporate users
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/corporate-users")

            # Assertions: Check if the response is successful and matches the expected data
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Corporate users fetched successfully."
            assert "corporate_users" in response_json["data"]

            # Verify the users data
            corporate_users = response_json["data"]["corporate_users"]
            assert len(corporate_users) == 2

            # Verify the first user's data
            user1 = corporate_users[0]
            assert user1["fname"] == "John"
            assert user1["verified"] is True
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_empty_list(override_get_current_user, mocker, session):
    """
    Test fetching corporate users when there are no users in the corporate.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Mock get_corporate_users to return an empty list
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_corporate_users',
            return_value=[]
        )
        mock_corporate_admin_user = mocker.Mock()
        
        mock_corporate_admin_user.corporate_id = 1

        # Mock UserRepo.get_by_id to return this corporate admin user specifically for this test
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_corporate_admin_user
        )

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/corporate-admin/corporate-users")

        # Assertions
        assert response.status_code == 200
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == "No corporate users found."
        assert "corporate_users" in response_json["data"]
        assert len(response_json["data"]["corporate_users"]) == 0

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_no_corporate_id(override_get_current_user, mocker, session):
    """
    Test fetching corporate users when the current user has no corporate_id.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Create a mock user object with no corporate_id
        mock_corporate_admin_user = mocker.Mock()
        mock_corporate_admin_user.id = 12345
        mock_corporate_admin_user.corporate_id = None  # No corporate_id

        # Mock get_by_id to return this user
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_corporate_admin_user
        )

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/corporate-admin/corporate-users")

        # Assertions
        assert response.status_code == 400
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Corporate ID not found for the current user."

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_unauthorized_access( mocker, session):
    """
    Test fetching corporate users with a user lacking proper permissions.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/corporate-admin/corporate-users")

        # Assertions
        assert response.status_code == 403
        response_json = response.json()
        assert response_json["detail"] == "Not authenticated"

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_invalid_verified_parameter(override_get_current_user, mocker, session):
    """
    Test fetching corporate users with an invalid value for the verified parameter.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/corporate-admin/corporate-users?verified=invalid")

        # Assertions
        assert response.status_code == 422
        response_json = response.json()
        assert response_json["detail"][0]["msg"] == "Input should be a valid boolean, unable to interpret input"

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_users_fetch_error(override_get_current_user, mocker, session):
    """
    Test fetching corporate users when an error occurs during user fetching.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Mock get_corporate_users to raise an exception
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_corporate_users',
            side_effect=Exception("Database connection error")
        )

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/corporate-admin/corporate-users")

        # Assertions
        assert response.status_code == 500
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "An unexpected error occurred while fetching corporate users."
