from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceNotFoundError
from decouple import config


from fastapi import HTTPException
from urllib.parse import unquote
import mimetypes
import os

from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Example Azure Blob connection string
AZURE_CONNECTION_STRING = config("AZURE_CONNECTION_STRING")
CONTAINER_NAME = "amua-kyc-documents"

async def download_kyc_document_service(file_url: str) -> dict:
    """
    Downloads the KYC document from Azure Blob Storage.
    
    Args:
        file_url (str): The URL of the file to download.
        
    Returns:
        dict: A dictionary containing the downloaded data, filename, and MIME type.
    """
    logger.info(f"Received request to download KYC document from URL: {file_url}")
    file_url = unquote(file_url)

    try:
        # Initialize BlobServiceClient
        blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)

        # Create the blob path with company folder
        blob_path = '/'.join(file_url.split('/')[4:])  # Skip the first 4 parts of the URL

        # Get the blob client for the specific path
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)

        # Try to download the blob data
        try:
            # Download the blob data
            data = blob_client.download_blob().readall()

            # Get the filename from the blob path
            filename = blob_path.split('/')[-1]

            # Guess the MIME type of the file based on its extension
            mime_type, _ = mimetypes.guess_type(filename)
            if mime_type is None:
                # Use a generic MIME type if the exact one can't be guessed
                mime_type = "application/octet-stream"

            return {
                "data": data,
                "filename": filename,
                "mime_type": mime_type
            }

        except ResourceNotFoundError:
            raise HTTPException(status_code=404, detail="File not found")

    except Exception as e:
        logger.error(f"An error occurred: {e}")
        raise HTTPException(
            status_code=e.status_code if hasattr(e, 'status_code') else 500,
            detail=e.detail if hasattr(e, 'detail') else "Failed to download KYC document."
        )
