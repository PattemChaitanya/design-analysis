import os
import re
import logging
from PIL import Image
from fastapi import HTTPException
from urllib.parse import urlparse
from typing import Set

# Configure logging
logger = logging.getLogger(__name__)

# Configuration
ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif'}
ALLOWED_URL_SCHEMES = ['http', 'https']


def validate_url(url: str) -> bool:
    """
    Validate if a URL is properly formatted and uses allowed schemes

    Args:
        url: URL to validate

    Returns:
        bool: True if URL is valid, False otherwise
    """
    try:
        result = urlparse(url)
        return all([
            result.scheme in ALLOWED_URL_SCHEMES,
            result.netloc,
            '.' in result.netloc
        ])
    except Exception as e:
        logger.error(f"Error validating URL: {str(e)}")
        return False


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and invalid characters."""
    # Remove any directory components
    filename = os.path.basename(filename)
    # Replace any non-alphanumeric characters (except dots) with underscores
    filename = re.sub(r'[^\w\-\.]', '_', filename)
    return filename


def is_valid_image(file_path: str) -> bool:
    """Validate if the file is a valid image."""
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception as e:
        logger.error(f"Image validation failed for {file_path}: {str(e)}")
        return False


def cleanup_file(file_path: str) -> None:
    """Safely cleanup a file."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Successfully cleaned up file: {file_path}")
    except Exception as e:
        logger.error(f"Failed to clean up file {file_path}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error during file cleanup"
        )


def validate_url(url: str, allowed_extensions: Set[str] = None) -> bool:
    """Validate URL structure and allowed schemes."""
    if allowed_extensions is None:
        allowed_extensions = ALLOWED_EXTENSIONS

    try:
        # Parse URL
        parsed = urlparse(url)

        # Check basic URL structure
        if not all([parsed.scheme, parsed.netloc]):
            return False

        # Check scheme
        if parsed.scheme not in ALLOWED_URL_SCHEMES:
            return False

        # Check for common image extensions or Figma URLs
        path_lower = parsed.path.lower()

        # Check if it's a direct image URL
        if any(path_lower.endswith(ext) for ext in allowed_extensions):
            return True

        # Check if it's a Figma URL
        if 'figma.com' in parsed.netloc.lower():
            # Split the path into components
            path_parts = path_lower.split('/')
            # Valid patterns:
            # /file/{key}
            # /file/{key}/design
            if len(path_parts) >= 3 and path_parts[1] == 'file':
                if len(path_parts) == 3:  # Basic file view
                    return True
                # Design view
                if len(path_parts) == 4 and path_parts[3] == 'design':
                    return True
            return False

        return False

    except Exception as e:
        logger.error(f"Error validating URL: {str(e)}")
        return False
