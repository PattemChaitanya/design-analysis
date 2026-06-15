from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Header, Depends
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, HttpUrl
import os
import logging
from typing import Dict, Any, Optional, List
from .services import analyze_design_async, analyze_design_from_url
from .core.utils import sanitize_filename, validate_image_url, is_safe_public_url
from .core.config import settings
from .api.endpoints import design, code
from .services.file_service import save_uploaded_file

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
ALLOWED_ORIGINS = [
    "http://localhost:3000",  # Development
    "http://localhost:5000",  # Local testing
    # Add your production domains here
]

# Initialize FastAPI app
app = FastAPI(
    title="Design Analysis API",
    description="API for analyzing UI/UX designs",
    version="1.0.0"
)

# Include routers
app.include_router(design.router, prefix="/api/design", tags=["design"])
app.include_router(code.router, prefix="/api/code", tags=["code"])

# Configure CORS with specific origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create all necessary directories
os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(settings.RESULTS_FOLDER, exist_ok=True)
os.makedirs(settings.TEMP_FOLDER, exist_ok=True)
os.makedirs(settings.REPORTS_FOLDER, exist_ok=True)


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint for API health check."""
    return {
        "status": "ok",
        "message": "Design Analysis API is running",
        "version": "1.0.0"
    }


@app.post("/api/analyze/file")
async def analyze_design_endpoint(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Analyze a design file and return design insights.

    This is a legacy endpoint. New applications should use /api/design/analyze-design.
    """
    try:
        # Save the uploaded file
        file_path = await save_uploaded_file(file)

        # Run the analysis off the event loop
        result = await analyze_design_async(file_path)

        return {
            "success": True,
            "data": result
        }

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error in analyze_design_endpoint: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"success": False,
                     "detail": f"Error analyzing design: {str(e)}"}
        )


class UrlAnalysisRequest(BaseModel):
    url: str
    figma_file_key: Optional[str] = None
    access_token: Optional[str] = None


@app.get("/api/analyze/url")
async def analyze_url_endpoint(
    figma_file_key: Optional[str] = Query(
        None, description="Figma file key or URL"),
    url: Optional[str] = Query(None, description="Image URL to analyze"),
    access_token: Optional[str] = Query(
        None, description="Figma access token for private files")
) -> Dict[str, Any]:
    """
    Analyze a design from a URL and return design insights.

    This is a legacy endpoint. New applications should use /api/design/analyze/url.
    """

    if figma_file_key:
        return await design.analyze_figma_url(None, figma_file_key, access_token)

    if not url:
        return JSONResponse(
            status_code=400,
            content={"success": False,
                     "detail": "No URL provided for analysis"}
        )

    if not validate_image_url(url):
        return JSONResponse(
            status_code=400,
            content={"success": False, "detail": "Invalid URL format"}
        )

    if not is_safe_public_url(url):
        return JSONResponse(
            status_code=400,
            content={"success": False,
                     "detail": "URL resolves to a disallowed (non-public) address"}
        )

    try:
        result = await analyze_design_from_url(url)

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in analyze_url_endpoint: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"success": False,
                     "detail": f"Error analyzing design from URL: {str(e)}"}
        )


@app.get("/api/results/{filename}")
async def get_result_image(filename: str) -> FileResponse:
    """Get a result image by filename."""
    # Sanitize filename for security
    safe_filename = sanitize_filename(filename)
    file_path = os.path.join(settings.RESULTS_FOLDER, safe_filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Result not found")

    return FileResponse(file_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        workers=1
    )
