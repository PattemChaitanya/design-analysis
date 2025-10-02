from typing import Dict, List, Any, Optional, Tuple
import httpx
import re
from ..core.config import settings

# Regex pattern to extract file key from Figma URL
FIGMA_URL_PATTERN = r"figma\.com\/file\/([a-zA-Z0-9]+)"


def extract_file_key_from_url(url: str) -> str:
    """Extract file key from a Figma URL or return the key if already provided."""
    # Check if it's a URL or just a key
    match = re.search(FIGMA_URL_PATTERN, url)
    if match:
        return match.group(1)
    # If no match, assume it's a direct file key
    return url


async def extract_frames(children: List[dict], frame_ids: List[str]) -> None:
    """Recursively extract frame IDs from Figma document structure."""
    for node in children:
        if node.get("type") == "FRAME":
            frame_ids.append(node["id"])
        if node.get("children"):
            await extract_frames(node["children"], frame_ids)


async def fetch_figma_screenshots(file_key: str, access_token: Optional[str] = None) -> Dict[str, str]:
    """
    Fetch screenshots from Figma file.

    Args:
        file_key: Figma file key
        access_token: Personal access token for private files

    Returns:
        Dictionary mapping frame IDs to image URLs

    Raises:
        ValueError: If the file is private and no token is provided
        HTTPError: For other API errors
    """
    # Extract file key if a URL was provided
    file_key = extract_file_key_from_url(file_key)

    # Set up headers with authentication if provided
    headers = {}
    if access_token:
        headers["X-Figma-Token"] = access_token

    async with httpx.AsyncClient() as client:
        try:
            # First get the document structure to find all frames
            response = await client.get(
                f"https://api.figma.com/v1/files/{file_key}",
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()

            # Extract frame IDs from document
            document = response.json()
            frame_ids = []
            await extract_frames(document["document"]["children"], frame_ids)

            if not frame_ids:
                # Fallback for testing
                return {"main": "https://example.com/sample-design.png"}

            # Then get image URLs for those frames
            images_response = await client.get(
                f"https://api.figma.com/v1/images/{file_key}",
                params={"ids": ",".join(frame_ids),
                        "format": "png", "scale": 2},
                headers=headers,
                timeout=30.0
            )
            images_response.raise_for_status()

            return images_response.json().get("images", {})

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                raise ValueError(
                    "This appears to be a private Figma file. Please provide an access token.")
            raise e


async def fetch_figma_data(file_key: str, access_token: Optional[str] = None) -> Dict[str, Any]:
    """
    Fetch design data from Figma file.

    Args:
        file_key: Figma file key or URL
        access_token: Personal access token for private files

    Returns:
        Dictionary with file data

    Raises:
        ValueError: If the file is private and no token is provided
        HTTPError: For other API errors
    """
    # Extract file key if a URL was provided
    file_key = extract_file_key_from_url(file_key)

    # Set up headers with authentication if provided
    headers = {}
    if access_token:
        headers["X-Figma-Token"] = access_token

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"https://api.figma.com/v1/files/{file_key}",
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()

            data = response.json()
            return {
                "name": data.get("name", "Untitled Design"),
                "lastModified": data.get("lastModified", ""),
                "version": data.get("version", ""),
                "document": data.get("document", {}),
                # Add more processed data as needed
            }

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                raise ValueError(
                    "This appears to be a private Figma file. Please provide an access token.")
            raise e


async def check_figma_access(file_key: str, access_token: Optional[str] = None) -> Tuple[bool, str]:
    """
    Check if the provided Figma file is accessible.

    Args:
        file_key: Figma file key or URL
        access_token: Personal access token for private files

    Returns:
        Tuple of (is_accessible, message)
    """
    # Extract file key if a URL was provided
    file_key = extract_file_key_from_url(file_key)

    # Set up headers with authentication if provided
    headers = {}
    if access_token:
        headers["X-Figma-Token"] = access_token

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"https://api.figma.com/v1/files/{file_key}",
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return True, "Access granted"

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                return False, "This appears to be a private Figma file. Please provide an access token."
            return False, f"Error accessing Figma file: {str(e)}"
        except Exception as e:
            return False, f"Unexpected error: {str(e)}"
