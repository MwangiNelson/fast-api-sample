from fastapi import UploadFile, HTTPException
from decouple import config
from azure.storage.blob import BlobServiceClient
from fastapi import HTTPException


from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Example Azure Blob connection string
AZURE_CONNECTION_STRING = config("AZURE_CONNECTION_STRING")
CONTAINER_NAME = "amua-kyc-documents"


async def save_file_to_blob(file: UploadFile, company_name: str) -> str:
    """
    Saves a file to Azure Blob Storage in a company-specific folder.

    Args:
        file (UploadFile): The file to be saved.
        company_id (int): The ID of the company to organize the documents in their own folder.

    Returns:
        str: The URL to the saved file.
    """
    try:
        # Initialize BlobServiceClient
        blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)

        # Create the blob path with company folder
        blob_path = f"{company_name}/{file.filename}"

        # Get the blob client for the specific path
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)

        # Read file data and upload it to the specific path
        file_data = await file.read()
        blob_client.upload_blob(file_data, overwrite=True)

        # Return the URL of the uploaded file
        file_url = blob_client.url
        logger.info(f"File uploaded to Azure Blob Storage: {file_url}")

        return file_url

    except Exception as e:
        logger.error(f"Failed to save file to Azure Blob Storage: {e}")
        raise HTTPException(status_code=500, detail="Failed to save KYC document.")
