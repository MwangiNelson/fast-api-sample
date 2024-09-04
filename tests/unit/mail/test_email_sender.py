import pytest
from unittest.mock import AsyncMock, patch
from app.helpers.send_email import send_email, send_confirmation_email, send_notification_emails_to_admins, send_reset_code_email

@pytest.fixture
def mock_smtp():
    with patch('app.helpers.send_email.aiosmtplib.SMTP') as mock_smtp_class:
        mock_smtp = AsyncMock()
        mock_smtp_class.return_value.__aenter__.return_value = mock_smtp
        yield mock_smtp


@pytest.mark.asyncio
async def test_send_email_success(mock_smtp):
    """
    Test that the send_email function sends an email successfully.
    """
    # Act
    await send_email('jthuku490@gmail.com', 'Test User', 'Test Subject', 'Testing that the email is sent successfully')

    # Assert
    mock_smtp.login.assert_called_once()
    mock_smtp.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_confirmation_email(mock_smtp):
    """
    Test that the send_confirmation_email function sends an email successfully
    
    """
    # Arrange
    user = AsyncMock()
    user.email = 'jnduta141@gmail.com'
    user.fname = 'TestUser'

    # Act
    await send_confirmation_email(user)

    # Assert
    mock_smtp.login.assert_called_once()
    mock_smtp.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_notification_emails_to_admins(mock_smtp):
    """
    Test to mock the send_notification_emails_to_admins function
    """
    # Arrange
    user = AsyncMock()
    user.email = 'jnduta141@gmail.com'
    user.fname = 'TestUser'
    admins = [AsyncMock(email='jnduta141@gmail.com', fname='Admin1'), AsyncMock(email='jthuku490@gmail.com', fname='Admin2')]

    # Act
    await send_notification_emails_to_admins(user, admins)

    # Assert
    assert mock_smtp.login.call_count == len(admins)
    assert mock_smtp.send_message.call_count == len(admins)


@pytest.mark.asyncio
async def test_send_reset_code_email(mock_smtp):
    """
    Test and mock the send_reset_code_email function
    """
    # Arrange
    user = AsyncMock()
    user.email = 'jthuku490@gmail.com'
    user.fname = 'TestUser'
    user.reset_code = '123456'

    # Act
    await send_reset_code_email(user)

    # Assert
    mock_smtp.login.assert_called_once()
    mock_smtp.send_message.assert_called_once()