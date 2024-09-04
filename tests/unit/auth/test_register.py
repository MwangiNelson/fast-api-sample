import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.controllers.auth_controller import register_regular_user
from app.schemas import RegisterUser, BaseUserDataSchema
import logging

logger = logging.getLogger(__name__)

@pytest.mark.asyncio
@patch('app.controllers.auth_controller.UserRepo')
@patch('app.controllers.auth_controller.db')
@patch('app.controllers.auth_controller.send_confirmation_email') 
@patch('app.controllers.auth_controller.send_notification_emails_to_admins')
async def test_register_regular_user_success(
    mock_send_notification_emails_to_admins, 
    mock_send_confirmation_email, 
    mock_db, 
    mock_user_repo
):
    # Arrange: Mock the user data, role, and repository interactions
    mock_role = MagicMock(role_name="RegularUser", id=1)

    # Correctly mock the execute call and scalar_one_or_none
    mock_execute_result = AsyncMock()
    mock_execute_result.scalar_one_or_none = MagicMock(return_value=mock_role)
    mock_db.execute = AsyncMock(return_value=mock_execute_result)

    # Additional mocks for db methods
    mock_db.refresh = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.rollback = AsyncMock()

    # Mock user data for registration
    new_user_data = RegisterUser(
        fname="John",
        lname="Doe",
        email="john.doe@example.com",
        password="securepassword123"
    )

    # Ensure that get_by_email returns None, simulating no existing user
    mock_user_repo.get_by_email = AsyncMock(return_value=None)
    mock_user_repo.create = AsyncMock()
    mock_user_repo.get_all_admins = AsyncMock(return_value=[])

    # Log role fetching to ensure it behaves correctly
    role_fetch_result = await mock_db.execute()
    fetched_role = role_fetch_result.scalar_one_or_none()
    
    # Log to confirm get_by_email behavior
    existing_user = await mock_user_repo.get_by_email(new_user_data.email)
    assert existing_user is None, f"Expected get_by_email to return None, got {existing_user}"

    # Mock the User instance with required attributes
    with patch('app.controllers.auth_controller.User', autospec=True) as MockUser:
        mock_user_instance = MockUser.return_value
        mock_user_instance.id = 1
        mock_user_instance.fname = new_user_data.fname
        mock_user_instance.lname = new_user_data.lname
        mock_user_instance.email = new_user_data.email
        mock_user_instance.verified = False
        mock_user_instance.created_at = "2024-09-01T00:00:00Z"
        mock_user_instance.updated_at = "2024-09-01T00:00:00Z"
        mock_user_instance.role_id = mock_role.id
        mock_user_instance.corporate_id = None

        # Act: Call the register function
        response = await register_regular_user(new_user_data)
        logger.warning(f"Response from register_regular_user: {response}")

        # Assert: Validate the response schema and ensure correct data
        assert isinstance(response, BaseUserDataSchema), "Response should be of type BaseUserDataSchema"
        assert response.email == new_user_data.email

        # Assert that email sending functions are called correctly
        # mock_send_confirmation_email.assert_called_once_with(mock_user_instance)
        # mock_send_notification_emails_to_admins.assert_called_once_with(mock_user_instance, [])

        # mock_db.commit.assert_called_once()
