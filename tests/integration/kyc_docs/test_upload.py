from unittest.mock import AsyncMock
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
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
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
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

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_invalid_document_type(override_get_current_user, mocker, session):
    """
    Test KYC document upload with invalid document type.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)
        try:
            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "InvalidType"}  # Invalid document type
                )
            assert response.status_code == 422  # Expecting validation error
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_missing_file(override_get_current_user, mocker, session):
    """
    Test KYC document upload without a file.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)
        try:
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    data={"document_type": "Identity Document"}  # Missing file
                )
            assert response.status_code == 422  # Expecting validation error for missing file
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_user_not_found(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the user does not exist.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=None)  # Simulate user not found
        try:
            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )
            assert response.status_code == 404  # User not found
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_corporate_not_found(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the corporate entity does not exist.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)  # Simulate corporate not found
        try:
            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )
            assert response.status_code == 404  # Corporate not found
        finally:
            await session_instance.close()


import pytest
from httpx import AsyncClient
from fastapi import UploadFile
import io
from unittest.mock import AsyncMock
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_blob_storage_failure(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the file upload to Azure Blob Storage fails.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Ensure we patch the function in the correct module context (where it's used in the code)
            # Specifically patch the `save_file_to_blob` method in the context of the kyc_controller.
            mock_save_file_to_blob = AsyncMock(side_effect=Exception("Blob storage error"))
            
            # The patch should target the module where the function is used, not where it’s defined.
            mocker.patch('app.controllers.corporate.kyc_controller.save_file_to_blob', mock_save_file_to_blob)

            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions: Check if the response indicates a 500 error
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "Failed to upload the KYC document" in response_json["message"]
        finally:
            await session_instance.close()
