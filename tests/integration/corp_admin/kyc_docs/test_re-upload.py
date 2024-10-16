from unittest.mock import AsyncMock
from app.models.kyc_document import KycDocument
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException, UploadFile
import io
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_via_put(override_get_current_user, mocker, session):
    """
    Test KYC document replacement via PUT request.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document to simulate fetching it by document ID
        existing_document_id = 1
        existing_document = KycDocument(
            id=existing_document_id,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=12345
        )

        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        # Mock the GCP file upload
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")

        try:
            # Perform the PUT request for document replacement
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/upload/{existing_document_id}",  # Include document_id in the URL
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assertions: Should return 200 for successful replacement
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "updated_test_kyc_document.pdf" in response_json["data"]["file_url"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_not_found(override_get_current_user, mocker, session):
    """
    Test trying to replace a non-existent KYC document returns 404.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Simulate no existing document
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=None)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    "/corporate-admin/kyc/upload/999",  # Use a non-existent document ID
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 404
            assert response.status_code == 404
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "KYC document not found" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_permission_denied(override_get_current_user, mocker, session):
    """
    Test trying to replace a KYC document uploaded by another user returns 403.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock an existing document uploaded by a different user
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=999  # A different user
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    "/corporate-admin/kyc/upload/1",  # Use existing document ID
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 403
            assert response.status_code == 403
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "You do not have permission" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_unsupported_file_type(override_get_current_user, mocker, session):
    """
    Test trying to replace a KYC document with an unsupported file type returns 400.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=12345
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        # Prepare a file with an unsupported file type (e.g., .txt)
        test_file = UploadFile(filename="test_kyc_document.txt", file=io.BytesIO(b"Dummy content"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/upload/1",  # Use valid document ID
                    files={"file": ("test_kyc_document.txt", test_file.file, "text/plain")}
                )

            # Assert that it returns a 400 for unsupported file type
            assert response.status_code == 400
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "Unsupported file type" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_upload_failure(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when the file upload to Cloud Storage fails.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=12345
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        # Mock the GCP file upload to simulate a failure
        mock_save_file_to_blob = AsyncMock(side_effect=Exception("Blob storage error"))
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', mock_save_file_to_blob)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/upload/1",  # Use valid document ID
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 500 error due to upload failure
            assert response.status_code == 500
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "An error occurred during KYC upload" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_file_already_exists_no_overwrite(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when the file already exists, and overwrite is False.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=12345
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        test_file = UploadFile(filename="existing_test_kyc_document.pdf", file=io.BytesIO(b"Existing Dummy content"))

        # Mock the GCP file upload to simulate the file already exists
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', side_effect=HTTPException(status_code=409, detail="File already exists"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/upload/1",  # Use valid document ID
                    files={"file": ("existing_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 409 due to file conflict
            assert response.status_code == 409
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "File already exists" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_with_overwrite(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when overwrite is True, replacing the old file.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=12345
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        # Mock the GCP file upload to allow overwrite
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/upload/1",  # Use valid document ID
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns 200 for successful replacement
            assert response.status_code == 200
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "updated_test_kyc_document.pdf" in response_json["data"]["file_url"]
        finally:
            await session_instance.close()
