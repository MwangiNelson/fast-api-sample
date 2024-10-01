from fastapi import UploadFile, HTTPException
from decouple import config
from azure.storage.blob import BlobServiceClient
from azure.storage.blob import BlobClient
from fastapi import HTTPException
import os
import aiohttp
import aiofiles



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


async def download_file_from_url(url: str, download_path: str) -> str:
    """
    Downloads a file from Azure Blob Storage using the URL.

    Args:
        url (str): The URL of the file to download.
        download_path (str): The local path where the file should be saved.

    Returns:
        str: The path to the downloaded file.

    Raises:
        HTTPException: If the download fails.
    """
    try:
        print("*********************************************************")
        # Extract the filename from the URL
        filename = url.split('/')[-1]
        full_path = os.path.join(download_path, filename)
        
        # Ensure the download directory exists
        os.makedirs(download_path, exist_ok=True)
        print("Download path: ", full_path)

        
        try:
            blob_client = BlobClient.from_blob_url(url)
            with open(full_path, "wb") as file:
                blob_data = blob_client.download_blob()
                file.write(blob_data.readall())
            logger.info(f"File downloaded successfully using BlobClient: {full_path}")
            return full_path
        
        except Exception as azure_error:
            logger.warning(f"Failed to download using BlobClient, trying HTTP method: {azure_error}")

    except Exception as e:
        logger.error(f"Failed to download file from URL: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")