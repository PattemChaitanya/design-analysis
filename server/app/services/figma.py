from typing import Dict, List, Any, Optional, Tuple
import httpx
import re
from ..core.config import settings

# Regex pattern to extract file key from a Figma URL.
# Figma serves designs under both /file/ (legacy) and /design/ (current) paths.
FIGMA_URL_PATTERN = r"figma\.com/(?:file|design)/([a-zA-Z0-9]+)"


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


async def check_figma_access(
    file_key: str, access_token: Optional[str] = None
) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
    """
    Check access to a Figma file and resolve its first rendered screenshot.

    Args:
        file_key: Figma file key or URL
        access_token: Personal access token for private files

    Returns:
        Tuple of (is_accessible, image_url, metadata).
        - is_accessible is False when the file is private and the token is
          missing/invalid (HTTP 403).
        - image_url is the PNG URL of the first frame, or None when the file
          contains no frames to render.
        - metadata holds the file's name/lastModified/version (None on 403).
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
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                return False, None, None
            raise

        data = response.json()
        metadata = {
            "name": data.get("name", "Untitled Design"),
            "lastModified": data.get("lastModified", ""),
            "version": data.get("version", ""),
        }

        # Find every frame so we can render it to an image
        frame_ids: List[str] = []
        await extract_frames(
            data.get("document", {}).get("children", []), frame_ids)

        image_url = None
        if frame_ids:
            images_response = await client.get(
                f"https://api.figma.com/v1/images/{file_key}",
                params={"ids": ",".join(frame_ids),
                        "format": "png", "scale": 2},
                headers=headers,
                timeout=30.0
            )
            images_response.raise_for_status()
            images = images_response.json().get("images", {})
            image_url = next(
                (url for url in images.values() if url), None)

        return True, image_url, metadata
