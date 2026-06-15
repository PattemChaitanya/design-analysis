from fastapi import APIRouter, HTTPException, File, UploadFile, Form
from fastapi.responses import JSONResponse
from typing import Optional, Dict
from app.core.config import settings
from app.services.code_review import analyze_code
from app.services.file_service import process_multiple_files
from app.core.utils import validate_url, is_safe_public_url

router = APIRouter()


@router.post("/review-code")
async def review_code(
    js_file: Optional[UploadFile] = File(None),
    css_file: Optional[UploadFile] = File(None),
    html_file: Optional[UploadFile] = File(None),
    url: str = Form("")
):
    """Review code files or website URL for issues and best practices."""
    try:
        if url:
            # Validate URL if provided
            if not validate_url(url):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid URL provided"
                )
            # Block fetches to internal/private hosts (SSRF guard)
            if not is_safe_public_url(url):
                raise HTTPException(
                    status_code=400,
                    detail="URL resolves to a disallowed (non-public) address"
                )
        elif not any([js_file, css_file, html_file]):
            raise HTTPException(
                status_code=400,
                detail="No files or URL provided for review"
            )

        # Process uploaded files using the file service
        files_dict = {
            "js_file": js_file,
            "css_file": css_file,
            "html_file": html_file
        }

        file_paths = await process_multiple_files(files_dict)

        # Use code review service
        result = await analyze_code(
            file_paths.get("js_file"),
            file_paths.get("css_file"),
            file_paths.get("html_file"),
            url
        )

        # Check if there's a validation error
        if result.get("validation") and not result["validation"]["is_valid"]:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "message": "Missing required files",
                    "missing_files": result["validation"]["missing_files"],
                    "suggestions": result.get("suggestions", [])
                }
            )

        return JSONResponse(content={
            "success": True,
            "issues": result.get("issues", []),
            "suggestions": result.get("suggestions", []),
            "best_practices": result.get("best_practices", [])
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing code review: {str(e)}"
        )
