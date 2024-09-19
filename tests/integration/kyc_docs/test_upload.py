from app.utils.auth.user_utils import fetch_role_by_name
from httpx import AsyncClient, ASGITransport
import pytest
import io
from fastapi import UploadFile
from app.main import app
from app.utils.seeders.role_seeder import seed_roles
from sqlalchemy import text
from app.utils.auth.hashing import hash_password
from app.schemas import UserRole
from unittest.mock import patch

@pytest.mark.asyncio
@patch('app.repositories.auth_repository.get_current_user')
async def test_kyc_upload_no_real_token(mock_get_current_user, corporate_admin_user):
    """
    Test KYC document upload without needing a valid token.
    """
    # Mock the current user to bypass the token requirement
    mock_get_current_user.return_value = corporate_admin_user

    # Prepare the file upload data
    test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

    # Perform the request with AsyncClient, no real token required
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/kyc/upload",
            files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
            data={"document_type": "Identity Document"}
        )

    # Assertions
    assert response.status_code == 201, f"Expected 201, got {response.status_code}"
    response_json = response.json()
    assert response_json["status"] == "success"
    assert "file_url" in response_json["data"]
