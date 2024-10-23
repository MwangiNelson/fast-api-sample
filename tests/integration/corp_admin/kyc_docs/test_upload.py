from unittest.mock import AsyncMock
from app.models.kyc_document import KycDocument
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import UploadFile
import io
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)


# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_upload_invalid_document_type(override_get_current_user, mocker, session):
#     """
#     Test KYC document upload with invalid document type.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         logger.debug("Inserting mock corporate and user")
#         await insert_mock_corporate_and_user(session_instance)
#         logger.debug("Mock corporate and user inserted")
#         try:
#             test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post(
#                     "/corporate-admin/kyc/upload",
#                     files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
#                     data={"document_type": "InvalidType"}  # Invalid document type
#                 )
#             assert response.status_code == 422  # Expecting validation error
#         finally:
#             await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_upload_missing_file(override_get_current_user, mocker, session):
#     """
#     Test KYC document upload without a file.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await insert_mock_corporate_and_user(session_instance)
#         try:
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post(
#                     "/corporate-admin/kyc/upload",
#                     data={"document_type": "Identity Document"}  # Missing file
#                 )
#             assert response.status_code == 422  # Expecting validation error for missing file
#         finally:
#             await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_upload_user_not_found(override_get_current_user, mocker, session):
#     """
#     Test KYC document upload when the user does not exist.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=None)  # Simulate user not found
#         try:
#             test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post(
#                     "/corporate-admin/kyc/upload",
#                     files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
#                     data={"document_type": "Identity Document"}
#                 )
#             assert response.status_code == 404  # User not found
#         finally:
#             await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_upload_corporate_not_found(override_get_current_user, mocker, session):
#     """
#     Test KYC document upload when the corporate entity does not exist.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)  # Simulate corporate not found
#         try:
#             test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post(
#                     "/corporate-admin/kyc/upload",
#                     files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
#                     data={"document_type": "Identity Document"}
#                 )
#             assert response.status_code == 404  # Corporate not found
#         finally:
#             await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_blob_storage_failure(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the file upload to Cloud Storage fails.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Ensure we patch the function in the correct module context (where it's used in the code)
            # Specifically patch the `save_file_to_blob` method in the context of the kyc_controller.
            mock_save_file_to_blob = AsyncMock(side_effect=Exception("Blob storage error"))
            
            # The patch should target the module where the function is used, not where it’s defined.
            mocker.patch('app.controllers.corporate.kyc_controller.GCPStorageService.save_file', mock_save_file_to_blob)

            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions: Check if the response indicates a 500 error
            logger.debug(f"Response: {response.json()}")

            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "An error occurred during KYC upload" in response_json["message"]
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_existing_document_no_overwrite(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the document already exists and overwrite is False.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document to simulate the scenario
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', return_value=[
            KycDocument(document_type="Identity Document", file_path="some/path/to/doc.pdf")
        ])
        
        try:
            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions: Should return a 409 error since the document exists and overwrite is False
            assert response.status_code == 409, f"Expected 409, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "already exists" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_existing_document_with_overwrite(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when the document exists and overwrite is True.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document to simulate the scenario
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', return_value=[
            KycDocument(document_type="Identity Document", file_path="some/path/to/existing_document.pdf")
        ])
        test_file = UploadFile(filename="new_test_kyc_document.pdf", file=io.BytesIO(b"New Dummy content"))
        
        # Mock the GCP file upload
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")
        
        try:
            

            # Perform the request with overwrite=True
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("new_test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document", "overwrite": "True"}
                )

            # Assertions: Should return 201 for successful replacement
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "new_test_kyc_document.pdf" in response_json["data"]["file_url"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_new_document(override_get_current_user, mocker, session):
    """
    Test successful KYC document upload when no existing document is present.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Simulate no existing document
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', return_value=[])
        test_file = UploadFile(filename="new_test_kyc_document.pdf", file=io.BytesIO(b"New Dummy content"))
        # Mock the GCP file upload
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")

        try:
            

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("new_test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions: Should return 201 for successful upload
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "new_test_kyc_document.pdf" in response_json["data"]["file_url"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_invalid_file_type(override_get_current_user, mocker, session):
    """
    Test KYC document upload with an unsupported file type.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Prepare a file with an unsupported file type (e.g., .txt)
            test_file = UploadFile(filename="test_kyc_document.txt", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc/upload",
                    files={"file": ("test_kyc_document.txt", test_file.file, "text/plain")},
                    data={"document_type": "Identity Document"}
                )

            # Assertions: Expecting a 400 error for unsupported file type
            assert response.status_code == 400, f"Expected 400, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "Unsupported file type" in response_json["message"]
        finally:
            await session_instance.close()
