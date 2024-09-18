import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.schemas import TokenDataSchema, UserRole
from app.repositories.auth_repository import get_current_user, corporate_admin_permission_required

# Sample token data
valid_token_data = {
    "email": "admin@corporate.com",
    "user_id": "12345",
    "user_role": "corporate_admin",
}

valid_user_permissions = {
    "corporate_documents": ["read", "write"]
}

@pytest.mark.asyncio
@patch('app.repositories.auth_repository.JWTRepository')
@patch('app.repositories.auth_repository.UserRepo')
async def test_get_current_user_valid_token(mock_user_repo, mock_jwt_repo):
    mock_jwt_repo.return_value.decode_token.return_value = valid_token_data
    mock_user_repo.get_user_permissions_by_role = AsyncMock(return_value=valid_user_permissions)
    
    token_data_schema = await get_current_user(token="valid_token")
    
    assert token_data_schema.email == "admin@corporate.com"
    assert token_data_schema.user_id == 12345
    assert token_data_schema.role_name == "corporate_admin"
    assert token_data_schema.permissions == valid_user_permissions

@pytest.mark.asyncio
@patch('app.repositories.auth_repository.JWTRepository')
async def test_get_current_user_invalid_token_structure(mock_jwt_repo):
    mock_jwt_repo.return_value.decode_token.return_value = "invalid_data"  # Not a dict
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="invalid_token")
    
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Invalid token data structure."

@pytest.mark.asyncio
@patch('app.repositories.auth_repository.JWTRepository')
async def test_get_current_user_jwt_error(mock_jwt_repo):
    mock_jwt_repo.return_value.decode_token.side_effect = Exception("Token decoding error")
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="broken_token")
    
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Could not validate credentials."

valid_user_permissions = {
    "wallet": ["view_balance_own", "deposit_funds_own"],
    "billing": ["view_own"],
    "corporate_documents": ["upload_own", "view_own"]
}

# Mock function to simulate route handler
async def mock_function(*args, **kwargs):
    return "Success"

@pytest.mark.asyncio
async def test_permission_required_valid_user():
    # Mock user with corporate admin role and valid permission
    current_user = TokenDataSchema(
        email="admin@corporate.com",
        user_id="12345",
        role_name=UserRole.CORPORATE_ADMIN.value,
        permissions=valid_user_permissions
    )

    # Wrap mock_function with the decorator
    decorated_function = corporate_admin_permission_required("wallet", "view_balance_own")(mock_function)
    
    # Call the decorated function with the mock user
    result = await decorated_function(current_user=current_user)
    
    # Check the result of the function call
    assert result == "Success"


@pytest.mark.asyncio
async def test_permission_required_not_admin():
    # Mock user who is not a corporate admin
    current_user = TokenDataSchema(
        email="user@company.com",
        user_id="54321",
        role_name="RegularUser",
        permissions=valid_user_permissions
    )

    # Wrap mock_function with the decorator
    decorated_function = corporate_admin_permission_required("wallet", "view_balance_own")(mock_function)
    
    # Call the decorated function and expect an HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await decorated_function(current_user=current_user)
    
    # Check that the exception has the correct status code and detail
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Only Corporate Admins can access this resource."


@pytest.mark.asyncio
async def test_permission_required_permission_denied():
    # Mock corporate admin without the required permission
    current_user = TokenDataSchema(
        email="admin@corporate.com",
        user_id="12345",
        role_name=UserRole.CORPORATE_ADMIN.value,
        permissions={"corporate_documents": ["view_own"]}  # Permission dict lacks "upload_own"
    )

    # Wrap mock_function with the decorator
    decorated_function = corporate_admin_permission_required("corporate_documents", "upload_own")(mock_function)
    
    # Call the decorated function and expect an HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await decorated_function(current_user=current_user)
    
    # Check that the exception has the correct status code and detail
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Permission denied."