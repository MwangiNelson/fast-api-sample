import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import status
from app.main import app
from app.models.kyc_document import KycDocument
from tests.integration.test_utils import insert_mock_corporate_and_user
import logging
from app.helpers.logging_config import get_logger
from app.main import app

logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_download_kyc_document(override_get_current_user, mocker, session):
    """
    Test successful download of a KYC document from Google Cloud Storage.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.routes.corp_admin_routes.confirm_file_belongs_to_corporate', return_value=True)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the file URL
        mock_file_url = "https://storage.googleapis.com/amua-kyc-documents/stringcorporate/sample (4).pdf"
        
        # Mock the GCP Storage service method that retrieves the file
        mocker.patch(
            'app.services.gcp_storage_service.GCPStorageService.download_file',
            return_value={
                "data": b'Dummy content',
                "filename": "sample (4).pdf",
                "mime_type": "application/pdf"
            }
        )

        # Perform the request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get(
                "/corporate-admin/kyc_documents/download",
                params={"file_url": mock_file_url},
                headers={"Authorization": "Bearer valid_token"}  # Assuming a valid JWT token
            )

        logger.info(f"#@************************************************************************************************")
        logger.info(f"Response: {response}")
        logger.info(f"Response content: {response.content}")

        # Assertions: Should return 200 for successful download
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert response.content == b'Dummy content'  # Check the content of the response

@pytest.mark.asyncio(loop_scope='session')
async def test_download_kyc_document_missing_file_url(override_get_current_user, mocker, session):
    """
    Test trying to download a KYC document without providing a file URL.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.routes.corp_admin_routes.confirm_file_belongs_to_corporate', return_value=True)

        # Perform the request without providing a file URL
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get(
                "/corporate-admin/kyc_documents/download",
                headers={"Authorization": "Bearer valid_token"}  # Assuming a valid JWT token
            )

        logger.info(f"Response: {response}")
        logger.info(f"Response content: {response.content}")

        # Assertions: Should return 422 for missing file URL
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        assert "file_url" in response.json()["detail"][0]["loc"], "Expected error for missing file_url"



@pytest.mark.asyncio(loop_scope='session')
async def test_download_kyc_document_unexpected_error(override_get_current_user, mocker, session):
    """
    Test an unexpected error during the download of a KYC document.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.routes.corp_admin_routes.confirm_file_belongs_to_corporate', return_value=True)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the file URL
        mock_file_url = "https://storage.googleapis.com/amua-kyc-documents/stringcorporate/sample (4).pdf"
        
        # Mock the GCP Storage service method that retrieves the file
        mocker.patch(
            'app.services.gcp_storage_service.GCPStorageService.download_file',
            side_effect=Exception("Unexpected error")
        )

        # Perform the request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get(
                "/corporate-admin/kyc_documents/download",
                params={"file_url": mock_file_url},
                headers={"Authorization": "Bearer valid_token"}  # Assuming a valid JWT token
            )

        logger.info(f"Response: {response}")
        logger.info(f"Response content: {response.content}")

        # Assertions: Should return 500 for unexpected error
        assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        assert "An error occurred while downloading the KYC document" in response.json()["message"]


@pytest.mark.asyncio(loop_scope='session')
async def test_download_kyc_document_not_found(override_get_current_user, mocker, session):
    """
    Test trying to download a non-existent KYC document.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the file URL
        mock_file_url = "https://storage.googleapis.com/amua-kyc-documents/stringcorporateghh/non_existent.pdf"
                # Mock the GCP Storage service method that retrieves the file
        mocker.patch(
            'app.services.gcp_storage_service.GCPStorageService.download_file',
            return_value={
                "data": b'Dummy content',
                "filename": "sample (4).pdf",
                "mime_type": "application/pdf"
            }
        )
        
        # Perform the request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get(
                "/corporate-admin/kyc_documents/download",
                params={"file_url": mock_file_url},
                headers={"Authorization": "Bearer valid_token"}  # Assuming a valid JWT token
            )

        logger.info(f"Response: {response}")
        logger.info(f"Response content: {response.content}")

        # Assertions: Should return 404 for non-existent document
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert "User not found." in response.json()["message"]