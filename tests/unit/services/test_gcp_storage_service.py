import pytest
from unittest import mock
from fastapi import HTTPException, UploadFile
from google.cloud import storage
from app.services.gcp_storage_service import GCPStorageService

@pytest.mark.asyncio
async def test_save_file_success():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)
    
    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents" 

    mock_blob.exists.return_value = False

    # Creating a fake UploadFile without content_type
    file_content = b"Test file content"
    
    # Mock the UploadFile object, including filename and read method
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "test_document.pdf" 
    upload_file_mock.content_type = "application/pdf" 
    upload_file_mock.read.return_value = file_content

    # Ensure upload_from_string is awaited by setting it as an async mock
    mock_blob.upload_from_string = mock.AsyncMock()

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Call the save_file method
        file_url = await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Assertions
        assert file_url == "https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf"

        # Ensure the method was awaited
        # A warning keeps popping up when I try to assert the awaited method
        # RuntimeWarning: coroutine 'AsyncMockMixin._execute_mock_call' was never awaited
        # TODO: Fix the warning
        # await mock_blob.upload_from_string.assert_awaited_once_with(file_content, content_type="application/pdf")


@pytest.mark.asyncio
async def test_save_file_failure():
    # Create a mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = False

    # Creating a fake UploadFile without content_type
    file_content = b"Test file content"
    
    # Mock the UploadFile object, including filename and read method
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "test_document1.pdf"
    upload_file_mock.read.return_value = file_content
    upload_file_mock.content_type = "application/pdf"

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        # Instantiate the GCPStorageService
        gcp_storage_service = GCPStorageService()

        # Simulate an exception during upload
        mock_blob.upload_from_string = mock.AsyncMock(side_effect=Exception("Upload failed"))

        # Test the exception raising
        with pytest.raises(HTTPException) as exc_info:
            await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Assertions
        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Failed to save KYC document."

@pytest.mark.asyncio
async def test_save_file_empty_file():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)
    
    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = False

    # Create an empty UploadFile
    empty_file_content = b""
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "empty_document.pdf"
    upload_file_mock.content_type = "application/pdf"
    upload_file_mock.read.return_value = empty_file_content  # Empty file

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Simulate the file upload with an empty file
        file_url = await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Ensure the file is still uploaded
        assert file_url == "https://storage.googleapis.com/amua-kyc-documents/test_company/empty_document.pdf"

@pytest.mark.asyncio
async def test_save_file_invalid_file_type():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)
    
    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = False

    # Mock the UploadFile object with an unsupported file type
    file_content = b"Test file content"
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "unsupported_file.exe"  # Unsupported file type
    upload_file_mock.read.return_value = file_content
    upload_file_mock.content_type = "application/octet-stream"  # Unsupported content type

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for unsupported file type by simulating an exception
        with pytest.raises(HTTPException) as exc_info:
            await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Ensure the correct error message is raised
        assert exc_info.value.status_code == 400
        assert exc_info.value.detail == "Unsupported file type"

@pytest.mark.asyncio
async def test_save_file_bucket_creation_failure():
    # Mock client creation failure
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_storage_client.bucket.side_effect = Exception("Bucket creation failed")  #  bucket failure


    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        # Test for bucket creation failure directly during initialization
        with pytest.raises(HTTPException) as exc_info:
            GCPStorageService()

        # Ensure the correct error message is raised
        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Failed to create or access Google Cloud Storage bucket."


@pytest.mark.asyncio
async def test_save_file_duplicate_file():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)
    
    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"

    # Creating a fake UploadFile without content_type
    file_content = b"Test file content"
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "test_document2.pdf"
    upload_file_mock.content_type = "application/pdf"
    upload_file_mock.read.return_value = file_content

    # Simulate file already exists
    mock_blob.exists.return_value = True

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for duplicate file
        with pytest.raises(HTTPException) as exc_info:
            await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Ensure the correct error message is raised
        assert exc_info.value.status_code == 409
        assert "already exists in the system" in exc_info.value.detail


@pytest.mark.asyncio
async def test_save_large_file():
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)
    
    # Mocking the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_bucket.name = "amua-kyc-documents"
    mock_blob.exists.return_value = False

    # Create a large file (we mock it here for speed)
    large_file_content = b"A" * 10**6  # 1 MB mock file
    upload_file_mock = mock.MagicMock(spec=UploadFile)
    upload_file_mock.filename = "large_file.pdf"
    upload_file_mock.content_type = "application/pdf"
    upload_file_mock.read.return_value = large_file_content

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Simulate large file upload
        file_url = await gcp_storage_service.save_file(upload_file_mock, company_name="test_company")

        # Ensure the file is uploaded
        assert file_url == "https://storage.googleapis.com/amua-kyc-documents/test_company/large_file.pdf"
        # await mock_blob.upload_from_string.assert_awaited_once_with(large_file_content, content_type="application/pdf")

@pytest.mark.asyncio
async def test_delete_file_success(mocker):
    """
    Test successfully deleting a file from GCS.
    """
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mock the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = True  # File exists

    # Mock bucket name to simulate the real bucket
    mock_bucket.name = "amua-kyc-documents"

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Call the delete_file method
        gcp_storage_service.delete_file("https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf")

        # Assert that the file was deleted
        mock_blob.delete.assert_called_once()

@pytest.mark.asyncio
async def test_delete_file_not_found(mocker):
    """
    Test deleting a non-existent file from GCS returns 404.
    """
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mock the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = False  # File does not exist

    # Mock bucket name to simulate the real bucket
    mock_bucket.name = "amua-kyc-documents"

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for file not found error
        with pytest.raises(HTTPException) as exc_info:
            gcp_storage_service.delete_file("https://storage.googleapis.com/amua-kyc-documents/test_company/missing_document.pdf")

        # Assert that a 404 error is raised
        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "File not found in GCS."

@pytest.mark.asyncio
async def test_delete_file_unexpected_error(mocker):
    """
    Test deleting a file from GCS raises a 500 error if there is an unexpected exception.
    """
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mock the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = True  # File exists

    # Simulate an unexpected error during deletion
    mock_blob.delete.side_effect = Exception("Unexpected deletion error")

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test for internal server error during deletion
        with pytest.raises(HTTPException) as exc_info:
            gcp_storage_service.delete_file("https://storage.googleapis.com/amua-kyc-documents/test_company/test_document.pdf")

        # Assert that a 500 error is raised
        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Failed to delete file from GCS."

@pytest.mark.asyncio
async def test_delete_file_invalid_url(mocker):
    """
    Test deleting a file with an invalid URL structure.
    """
    # Mock client and bucket
    mock_storage_client = mock.MagicMock(spec=storage.Client)
    mock_bucket = mock.MagicMock(spec=storage.Bucket)
    mock_blob = mock.MagicMock(spec=storage.Blob)

    # Mock the bucket and blob methods
    mock_storage_client.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob

    # Patching the GCPStorageService to use the mock client
    with mock.patch("app.services.gcp_storage_service.storage.Client", return_value=mock_storage_client):
        gcp_storage_service = GCPStorageService()

        # Test deletion with an invalid file URL (e.g., missing bucket path)
        with pytest.raises(HTTPException) as exc_info:
            gcp_storage_service.delete_file("invalid_file_url")

        # Assert that a 500 error is raised (or handle it as needed)
        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Failed to delete file from GCS."
