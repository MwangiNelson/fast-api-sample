import pytest
from httpx import AsyncClient
from fastapi import UploadFile
import io
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_no_real_token(override_get_current_user, mocker, session):
    """
    Test KYC document upload with mocked user and no real token.
    """

    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)
        try:
            # Prepare the file upload data
            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "file_name" in response_json["data"]
        finally:
            await session_instance.close()
