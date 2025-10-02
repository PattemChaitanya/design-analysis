import os
import shutil
import logging
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.core.utils import sanitize_filename, is_valid_image, cleanup_file

logger = logging.getLogger(__name__)


async def save_uploaded_file(file: UploadFile, directory: str = None) -> str:
    """
    Save an uploaded file to the specified directory and return the file path.

    Args:
        file: The uploaded file
        directory: Target directory (defaults to UPLOAD_FOLDER from settings)

    Returns:
        str: Path to the saved file
    """
    if directory is None:
        directory = settings.UPLOAD_FOLDER

    # Ensure directory exists
    os.makedirs(directory, exist_ok=True)

    # Sanitize filename
    safe_filename = sanitize_filename(file.filename)
    file_path = os.path.join(directory, safe_filename)

    try:
        # Save the file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Validate if it's an image (optional)
        if file.content_type and file.content_type.startswith('image/'):
            if not is_valid_image(file_path):
                cleanup_file(file_path)
                raise HTTPException(
                    status_code=400,
                    detail="Invalid image file"
                )

        return file_path

    except Exception as e:
        # Clean up any partially written file
        cleanup_file(file_path)
        logger.error(f"Error saving file {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error saving uploaded file: {str(e)}"
        )


async def process_multiple_files(files_dict):
    """
    Process multiple uploaded files and return a dictionary of file paths.

    Args:
        files_dict: Dictionary of file objects {name: UploadFile}

    Returns:
        dict: Dictionary of file paths {name: path}
    """
    result = {}

    for name, file in files_dict.items():
        if file is not None:
            result[name] = await save_uploaded_file(file)

    return result
