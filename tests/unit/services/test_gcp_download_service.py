import pytest
from unittest import mock
from fastapi import HTTPException, UploadFile
from google.cloud import storage
from app.services.gcp_storage_service import GCPStorageService

@pytest.mark.asyncio
async def test_download_file_success():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = True

    # Mock the blob's download_as_string method
    file_content = b"Test file content"
    mock_blob.download_as_string.return_value = file_content

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Call the download_file method
        file_url = "https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf"
        result = await gcp_storage_service.download_file(file_url)

        # Assertions
        assert result["data"] == file_content
        assert result["filename"] == "test_document.pdf"
        assert result["mime_type"] == "application/pdf"

@pytest.mark.asyncio
async def test_download_file_not_found():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = False

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for file not found error
        file_url = "https://storage.googleapis.com/amua-kyc-documents/test_company/missing_document.pdf"
        with pytest.raises(HTTPException) as exc_info:
            await gcp_storage_service.download_file(file_url)

        # Assert that a 404 error is raised
        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "File not found in GCS."

@pytest.mark.asyncio
async def test_download_file_unexpected_error():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = True

    # Simulate an unexpected error during download
    mock_blob.download_as_string.side_effect = Exception("Unexpected download error")

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for internal server error during download
        file_url = "https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf"
        with pytest.raises(HTTPException) as exc_info:
            await gcp_storage_service.download_file(file_url)

        # Assert that a 500 error is raised
        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Failed to download file from GCS."
        # test_download_file_success.py

@pytest.mark.asyncio
async def test_download_file_success():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = True

    # Mock the blob's download_as_string method
    file_content = b"Test file content"
    mock_blob.download_as_string.return_value = file_content

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Call the download_file method
        file_url = "https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf"
        result = await gcp_storage_service.download_file(file_url)

        # Assertions
        assert result["data"] == file_content
        assert result["filename"] == "test_document.pdf"
        assert result["mime_type"] == "application/pdf"
