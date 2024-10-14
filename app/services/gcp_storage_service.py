from fastapi import UploadFile, HTTPException
from google.cloud import storage
from decouple import config
import os

from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

GCP_CREDENTIALS_PATH = config("GCP_CREDENTIALS_PATH")
BUCKET_NAME = "amua-kyc-documents"

class GCPStorageService:
    def __init__(self):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GCP_CREDENTIALS_PATH
        self.client = storage.Client()
        self.bucket = self.client.bucket(BUCKET_NAME)

    async def save_file(self, file: UploadFile, company_name: str) -> str:
        """
        Saves a file to Google Cloud Storage in a company-specific folder.

        Args:
            file (UploadFile): The file to be saved.
            company_name (str): The name of the company/corporate to organize the documents in their own folder.

        Returns:
            str: The URL to the saved file.
        """
        try:
            # Blob path with company folder
            blob_path = f"{company_name}/{file.filename}"

            # Gets the blob object (this is like getting a reference to the file path in the bucket)
            blob = self.bucket.blob(blob_path)

            # Reads file data and upload it
            file_data = await file.read()
            blob.upload_from_string(file_data, content_type=file.content_type)

            # Returns the URL of the uploaded file
            file_url = f"https://storage.googleapis.com/{self.bucket.name}/{blob_path}"
            logger.info(f"File uploaded to Google Cloud Storage: {file_url}")


            return file_url

        except Exception as e:
            logger.error(f"Failed to save file to Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to save KYC document.")
