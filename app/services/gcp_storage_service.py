import os

from decouple import config
from fastapi import UploadFile, HTTPException
from google.cloud import storage
from google.auth.exceptions import DefaultCredentialsError

import mimetypes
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

    async def save_file(self, file: UploadFile, company_name: str, overwrite: bool = False, existing_file_path: str = None) -> str:
        """
        Saves a file to Google Cloud Storage in a company-specific folder.
        Optionally, it can overwrite the existing file.

        Args:
            file (UploadFile): The file to be saved.
            company_name (str): The name of the company/corporate to organize the documents in their own folder.
            overwrite (bool): Whether to overwrite the existing file if it already exists.
            existing_file_path (str): The path to the existing file that should be deleted before overwriting.

        Returns:
            str: The URL to the saved file.
        """
        # Check if the file type is supported
        if file.content_type not in self.allowed_content_types:
            logger.error(f"Unsupported file type: {file.content_type}")
            raise HTTPException(status_code=400, detail="Unsupported file type")

        try:
            # If we are overwriting and there is an existing file, delete it first
            if overwrite and existing_file_path:
                self.delete_file(existing_file_path)


            # Blob path with company folder for the new file
            blob_path = f"{company_name}/{file.filename}"

            # Gets the blob object for the new file
            blob = self.bucket.blob(blob_path)

            # Checks if the new file already exists (only relevant if overwrite=False)
            if blob.exists() and not overwrite:
                logger.error(f"File already exists: {file.filename}")
                raise HTTPException(
                    status_code=409,
                    detail=f"The file '{file.filename}' already exists in the system and cannot be uploaded again."
                )

            # Reads file data and uploads it
            file_data = await file.read()
            blob.upload_from_string(file_data, content_type=file.content_type)

            # Returns the URL of the uploaded file
            file_url = f"https://storage.googleapis.com/{self.bucket.name}/{blob_path}"
            logger.info(f"File uploaded to Google Cloud Storage: {file_url}")

            return file_url

        except HTTPException as e:
            raise e

        except Exception as e:
            logger.error(f"Failed to save file to Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to save KYC document.")
        
    def delete_file(self, file_url: str):
        """
        Deletes a file from Google Cloud Storage based on the file's URL.

        Args:
            file_url (str): The full URL of the file to delete.
        
        Raises:
            HTTPException: If the file cannot be found or deleted.
        """
        try:
            # Extract the relative path from the full file URL
            relative_path = file_url.replace(f"https://storage.googleapis.com/{self.bucket.name}/", "")
            logger.info(f"Deleting file: {relative_path}")

            # Get the blob object
            blob = self.bucket.blob(relative_path)

            # Check if the file exists and delete it
            if blob.exists():
                blob.delete()
                logger.info(f"Deleted file: {relative_path}")
            else:
                logger.warning(f"File {relative_path} not found in GCS, could not delete it.")
                raise HTTPException(status_code=404, detail="File not found in GCS.")
        except HTTPException as e:
            raise e
        
        except Exception as e:
            logger.error(f"Failed to delete file from Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to delete file from GCS.")


    # #download file and return             return {
    #             "data": data,
    #             "filename": filename,
    #             "mime_type": mime_type
    #         }

    async def download_file(self, file_url: str) -> dict:
        """
        Downloads a file from Google Cloud Storage based on the file's URL.

        Args:
            file_url (str): The full URL of the file to download.

        Returns:
            dict: A dictionary containing the downloaded data, filename, and MIME type.

        Raises:
            HTTPException: If the file cannot be found or downloaded.
        """
        try:
            # Extract the relative path from the full file URL
            relative_path = file_url.replace(f"https://storage.googleapis.com/{self.bucket.name}/", "")
            logger.info(f"Downloading file: {relative_path}")

            # Get the blob object
            blob = self.bucket.blob(relative_path)

            # Check if the file exists and download it
            if blob.exists():
                # Download the blob data
                data = blob.download_as_string()

                # Get the filename from the blob path
                filename = relative_path.split('/')[-1]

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
            else:
                logger.warning(f"File {relative_path} not found in GCS, could not download it.")
                raise HTTPException(status_code=404, detail="File not found in GCS.")
        except HTTPException as e:
            raise e
        
        except Exception as e:
            logger.error(f"Failed to download file from Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to download file from GCS.")