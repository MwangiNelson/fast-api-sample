from fastapi import UploadFile, HTTPException
from azure.storage.blob import BlobServiceClient
import os

from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Example Azure Blob connection string
AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING")
CONTAINER_NAME = "amua-kyc-documents"

async def save_file_to_blob(file: UploadFile):
    """
    Saves a file to Azure Blob Storage.

    Args:
        file (UploadFile): The file to be saved.

    Returns:
        str: The URL to the saved file.
    """
    try:
        blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=file.filename)
        file_data = await file.read()
        blob_client.upload_blob(file_data, overwrite=True)
        file_url = blob_client.url
        return file_url
    except Exception as e:
        logger.error(f"Failed to save file to Azure Blob Storage: {e}")
        raise HTTPException(status_code=500, detail="Failed to save KYC document.")
