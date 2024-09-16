from fastapi import UploadFile

async def save_file_to_blob(file: UploadFile):
    """
    Saves a file to the uploads directory.

    Args:
        file (UploadFile): The file to be saved.

    Returns:
        str: The path to the saved file.
    """
    pass