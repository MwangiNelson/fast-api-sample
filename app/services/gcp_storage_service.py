import os

from decouple import config
from fastapi import UploadFile, HTTPException
from google.cloud import storage
from google.auth.exceptions import DefaultCredentialsError

from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

GCP_CREDENTIALS_PATH = config("GCP_CREDENTIALS_PATH")
BUCKET_NAME = "amua-kyc-documents"


class GCPStorageService:
    def __init__(self):
        # Sets the environment variable for Google Cloud credentials
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GCP_CREDENTIALS_PATH

        self.client = self.create_client()
        self.bucket = self.create_bucket(BUCKET_NAME)
        self.allowed_content_types = ["application/pdf", "image/jpeg", "image/png"]

    def create_client(self):
        """
        Create Google Cloud Storage client.

        Returns:
            storage.Client: The Google Cloud Storage client object.

        Raises:
            HTTPException: Raised if there's an issue with Google Cloud credentials.
        """
        try:
            return storage.Client()
        except DefaultCredentialsError as e:
            logger.error(f"Google Cloud credentials error: {e}")
            raise HTTPException(status_code=500, detail="Invalid Google Cloud credentials.")
        except Exception as e:
            logger.exception(f"Unexpected error while creating the Google Cloud Storage client: {e}")
            raise HTTPException(status_code=500, detail="Failed to create Google Cloud Storage client.")

    def create_bucket(self, bucket_name: str):
        """
        Create or fetch an existing bucket from Google Cloud Storage.

        Args:
            bucket_name (str): The name of the bucket to retrieve or create.

        Returns:
            storage.Bucket: The bucket object.

        Raises:
            HTTPException: Raised for specific Google Cloud Storage-related errors.
        """
        try:
            bucket = self.client.bucket(bucket_name)
            if not bucket.exists():
                logger.info(f"Bucket '{bucket_name}' does not exist. Creating new bucket...")
                bucket = self.client.create_bucket(bucket_name)
                logger.info(f"Bucket '{bucket_name}' created successfully.")
            else:
                logger.info(f"Bucket '{bucket_name}' found.")
            return bucket
        except DefaultCredentialsError as e:
            logger.error(f"Google Cloud credentials error: {e}")
            raise HTTPException(status_code=500, detail="Invalid Google Cloud credentials.")
        except Exception as e:
            logger.exception(f"Unexpected error while creating or accessing the bucket: {e}")
            raise HTTPException(status_code=500, detail="Failed to create or access Google Cloud Storage bucket.")

    async def save_file(self, file: UploadFile, company_name: str) -> str:
        """
        Saves a file to Google Cloud Storage in a company-specific folder.

        Args:
            file (UploadFile): The file to be saved.
            company_name (str): The name of the company/corporate to organize the documents in their own folder.

        Returns:
            str: The URL to the saved file.
        """
        # Check if the file type is supported
        if file.content_type not in self.allowed_content_types:
            logger.error(f"Unsupported file type: {file.content_type}")
            raise HTTPException(status_code=400, detail="Unsupported file type")

        try:
            # Blob path with company folder
            blob_path = f"{company_name}/{file.filename}"

            # Gets the blob object
            blob = self.bucket.blob(blob_path)

            # Check if the file already exists
            if blob.exists():
                logger.error(f"File already exists: {file.filename}")
                raise HTTPException(status_code=409, detail="File already exists")

            # Reads file data and upload it
            file_data = await file.read()
            blob.upload_from_string(file_data, content_type=file.content_type)

            # Returns the URL of the uploaded file
            file_url = (
                f"https://storage.googleapis.com/{self.bucket.name}/{blob_path}"
            )
            logger.info(f"File uploaded to Google Cloud Storage: {file_url}")

            return file_url

        except HTTPException as e:
            raise e

        except Exception as e:
            logger.error(f"Failed to save file to Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to save KYC document.")
