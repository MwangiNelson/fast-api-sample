from unittest.mock import AsyncMock
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from azure.core.exceptions import ResourceNotFoundError
from unittest.mock import MagicMock


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_download_success(mock_jwt_bearer, mocker, session):
    """
    Test successful KYC document download.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        try:
            # Mock the blob client and its download_blob method
            mock_blob_data = b"Mock PDF content"
            mock_download_blob = MagicMock()
            mock_download_blob.readall.return_value = mock_blob_data
            
            mock_blob_client = MagicMock()
            mock_blob_client.download_blob.return_value = mock_download_blob
            
            mock_blob_service_client = MagicMock()
            mock_blob_service_client.get_blob_client.return_value = mock_blob_client
            
            # Mock the BlobServiceClient instantiation
            mocker.patch(
                'azure.storage.blob.BlobServiceClient.from_connection_string',
                return_value=mock_blob_service_client
            )
            
            file_url = "https://amuakycdocs.blob.core.windows.net/amua-kyc-documents/string/sample.pdf"
            
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    f"/admin/download_kyc_document?file_url={file_url}"
                )
                
            # Print debug information
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.content}")
            
            if response.status_code != 200:
                error_content = response.json()
                print(f"Error details: {error_content}")
                
            assert response.status_code == 200
            assert response.headers["Content-Type"] == "application/pdf"
            assert response.headers["Content-Disposition"] == f"attachment; filename=sample.pdf"
            assert response.content == mock_blob_data
            
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_download_blob_not_found(mock_jwt_bearer, mocker, session):
    """
    Test KYC document download when the blob is not found.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        try:
            # Mock the blob client and its download_blob method
            mock_blob_client = MagicMock()
            mock_blob_client.download_blob.side_effect = ResourceNotFoundError
            
            mock_blob_service_client = MagicMock()
            mock_blob_service_client.get_blob_client.return_value = mock_blob_client
            
            # Mock the BlobServiceClient instantiation
            mocker.patch(
                'azure.storage.blob.BlobServiceClient.from_connection_string',
                return_value=mock_blob_service_client
            )
            
            file_url = "https://amuakycdocs.blob.core.windows.net/amua-kyc-documents/string/sample.pdf"
            
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    f"/admin/download_kyc_document?file_url={file_url}"
                )
                
            # Print debug information
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.content}")
            
            if response.status_code != 200:
                error_content = response.json()
                print(f"Error details: {error_content}")
                
            assert response.status_code == 404
            assert response.json() == {"detail": "File not found"}
            
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_download_failure(mock_jwt_bearer, mocker, session):
    """
    Test KYC document download failure.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        try:
            # Mock the BlobServiceClient instantiation to raise an exception
            mocker.patch(
                'azure.storage.blob.BlobServiceClient.from_connection_string',
                side_effect=Exception("Mock exception")
            )
            
            file_url = "https://amuakycdocs.blob.core.windows.net/amua-kyc-documents/string/sample.pdf"
            
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    f"/admin/download_kyc_document?file_url={file_url}"
                )
                
            # Print debug information
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.content}")
            
            if response.status_code != 200:
                error_content = response.json()
                print(f"Error details: {error_content}")
                
            assert response.status_code == 500
            assert response.json() == {"detail": "Failed to download KYC document."}
            
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_download_missing_file_url(mock_jwt_bearer, mocker, session):
    """
    Test KYC document download without a file URL.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        try:
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    "/admin/download_kyc_document"
                )
                
            # Print debug information
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.content}")
            
            if response.status_code != 200:
                error_content = response.json()
                print(f"Error details: {error_content}")
                
            response_json = response.json()

            # Check the essential fields without worrying about the exact case or extra fields
            assert response_json['detail'][0]['loc'] == ['query', 'file_url']
            assert 'required' in response_json['detail'][0]['msg'].lower()  # Ignore case
            assert response_json['detail'][0]['type'] == 'missing'
            
        finally:
            await session_instance.close()