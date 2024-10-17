from unittest.mock import AsyncMock
from app.models.kyc_document import KycDocument
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_document_success(override_get_current_user, mocker, session):
    """
    Test successfully deleting a KYC document by a corporate admin.
    """
    async for session_instance in session:
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        existing_document = KycDocument(
            id=1,
            document_type="Identity Document",
            file_path="some/path/to/doc.pdf",
            uploaded_by_user_id=12345  # Same user as the admin user in the mock
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        # Mock the GCS delete operation
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.delete_file', return_value=None)

        # Perform the DELETE request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete(f"/corporate-admin/kyc/delete/1")

        # Assertions
        assert response.status_code == 200
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == "KYC document deleted successfully."

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_document_not_found(override_get_current_user, mocker, session):
    """
    Test trying to delete a non-existent KYC document returns 404.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Mock no document found
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=None)

        # Perform the DELETE request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/kyc/delete/999")

        # Assertions
        assert response.status_code == 404
        response_json = response.json()
        assert response_json["status"] == "error"
        assert "KYC document not found" in response_json["message"]

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_document_permission_denied(override_get_current_user, mocker, session):
    """
    Test trying to delete a KYC document uploaded by a different user returns 403.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock a document uploaded by a different user
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document",
            file_path="some/path/to/doc.pdf",
            uploaded_by_user_id=999  # Different user ID
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        # Perform the DELETE request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/kyc/delete/1")

        # Assertions
        assert response.status_code == 403
        response_json = response.json()
        assert response_json["status"] == "error"
        assert "You do not have permission" in response_json["message"]

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_document_file_deletion_failure(override_get_current_user, mocker, session):
    """
    Test KYC document deletion when file deletion from GCS fails.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock the existing document
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document",
            file_path="some/path/to/doc.pdf",
            uploaded_by_user_id=12345
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        # Simulate a GCS deletion failure
        mocker.patch('app.services.gcp_storage_service.GCPStorageService.delete_file', side_effect=Exception("GCS error"))

        # Perform the DELETE request
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.delete("/corporate-admin/kyc/delete/1")

        # Assertions
        assert response.status_code == 500
        response_json = response.json()
        assert response_json["status"] == "error"
        assert "An unexpected error occurred during KYC document deletion." in response_json["message"]
