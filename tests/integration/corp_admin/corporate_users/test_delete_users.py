import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from fastapi import status
from collections import namedtuple


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_user_success(override_get_current_user, mocker, session):
    """
    Test successful deletion of a corporate user.
    """
    async for session_instance in session:

        # Mock the database session globally
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Create a mock user that belongs to the same corporate as the admin
        MockUser = namedtuple('MockUser', ['id', 'corporate_id'])
        mock_user = MockUser(id=2, corporate_id=1)

        # Mock UserRepo.get_by_id to return the corporate user
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_user
        )

        # Mock UserRepo.delete to simulate user deletion
        mock_delete = mocker.patch('app.controllers.corporate.corporate_user_controller.UserRepo.delete')

        # Perform the delete request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/corporate-users/2")

        # Assertions
        assert response.status_code == status.HTTP_200_OK
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == "User has been deleted successfully."

        # Verify that the delete function was called with correct arguments
        mock_delete.assert_called_once_with(2)


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_user_not_found(override_get_current_user, mocker, session):
    """
    Test deleting a corporate user that does not exist.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Perform the delete request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/corporate-users/2")

        # Assertions
        assert response.status_code == status.HTTP_404_NOT_FOUND
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "User not found."

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_user_unauthorized(override_get_current_user, mocker, session):
    """
    Test deleting a corporate user that belongs to a different corporate.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Mock a user that belongs to a different corporate
        MockUser = namedtuple('MockUser', ['id', 'corporate_id'])
        mock_user = MockUser(id=2, corporate_id=20)  # Different corporate

        # Mock UserRepo.get_by_id to return this different corporate user
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_user
        )

        # Perform the delete request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/corporate-users/2")

        # Assertions
        assert response.status_code == status.HTTP_403_FORBIDDEN
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "You do not have permission to delete this user."

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_user_unexpected_error(override_get_current_user, mocker, session):
    """
    Test deleting a corporate user when an unexpected error occurs.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Mock a user that belongs to the same corporate
        MockUser = namedtuple('MockUser', ['id', 'corporate_id'])
        mock_user = MockUser(id=2, corporate_id=1)

        # Mock UserRepo.get_by_id to return the user
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.get_by_id',
            return_value=mock_user
        )

        # Mock UserRepo.delete to raise an unexpected exception
        mocker.patch(
            'app.controllers.corporate.corporate_user_controller.UserRepo.delete',
            side_effect=Exception("Unexpected error")
        )

        # Perform the delete request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/corporate-users/2")

        # Assertions
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "An unexpected error occurred while deleting the user."
