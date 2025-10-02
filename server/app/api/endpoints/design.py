from fastapi import APIRouter, HTTPException, File, UploadFile, Query, Body, Header, Request
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
import httpx
import os
import json
import uuid
from typing import Optional, Dict, Any
from app.core.config import settings
from app.services.figma import fetch_figma_data, fetch_figma_screenshots, extract_file_key_from_url, check_figma_access
from app.services.ai import analyze_design, analyze_design_from_url
from app.services.report_generator import generate_pdf_report
from app.services.file_service import save_uploaded_file

router = APIRouter()


@router.get("/design-review")
async def design_review(figma_file_key: str):
    """Get design review data from Figma file."""
    if not figma_file_key:
        raise HTTPException(status_code=400, detail="Missing Figma file key")

    try:
        design_data = await fetch_figma_data(figma_file_key)
        return JSONResponse(content={"success": True, "data": design_data})
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail="Error fetching Figma data")


@router.get("/analyze-figma")
async def analyze_figma(figma_file_key: str, access_token: Optional[str] = None):
    """Analyze Figma design using AI."""
    if not figma_file_key:
        raise HTTPException(status_code=400, detail="Missing Figma file key")

    try:
        # Fetch screenshots from Figm
        screenshots = await fetch_figma_screenshots(figma_file_key, access_token)

        if not screenshots:
            raise HTTPException(
                status_code=404, detail="No screenshots found in the Figma file")

        # Get the first screenshot URL
        first_image_url = next(iter(screenshots.values()))

        # Send to AI service for analysis
        async with httpx.AsyncClient() as client:
            ai_response = await client.post(
                f"{settings.AI_SERVICE_URL}/analyze-url",
                json={"imageUrl": first_image_url}
            )
            ai_response.raise_for_status()
            ai_data = ai_response.json()

        return JSONResponse(content={
            "success": True,
            "issues": ai_data.get("issues", []),
            "suggestions": ai_data.get("suggestions", []),
            "annotated_image": ai_data.get("annotated_image")
        })

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=500, detail=f"Error communicating with AI service: {str(e)}")
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing Figma design: {str(e)}")


@router.post("/analyze-design")
async def analyze_design_api(file: UploadFile = File(...)):
    """Analyze design file using AI."""
    try:
        # Use the file service to save the uploaded file
        file_path = await save_uploaded_file(file)

        # Run AI Analysis
        result = analyze_design(file_path)
        return {"status": "success", "data": result}
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing design: {str(e)}"
        )


class ReportRequest(BaseModel):
    analysis_data: Optional[str] = None
    design_id: Optional[str] = None
    file_name: Optional[str] = "design_analysis_report.pdf"


@router.post("/download-report")
async def download_report(
    request: ReportRequest = Body(...)
):
    """
    Generate and download a PDF report of the design analysis.
    Can accept either raw analysis data or a design ID to fetch stored data.
    """
    try:
        # Log the request for debugging
        print(
            f"Download report request received with file_name: {request.file_name}")
        print(f"Analysis data type: {type(request.analysis_data)}")
        if request.analysis_data and isinstance(request.analysis_data, str):
            print(f"Analysis data length: {len(request.analysis_data)}")
            print(f"Analysis data preview: {request.analysis_data[:100]}...")

        report_data = None

        # Check if we have the raw analysis data
        if request.analysis_data:
            # Parse the JSON string
            try:
                # The analysis_data should always be a string from the client
                if not isinstance(request.analysis_data, str):
                    raise ValueError(
                        f"analysis_data must be a string, got {type(request.analysis_data)}")

                # Try to parse the JSON string
                report_data = json.loads(request.analysis_data)
                print(f"First parse successful, got {type(report_data)}")

                # Handle double-encoded JSON (client might have stringified twice)
                if isinstance(report_data, str):
                    try:
                        print("Attempting second JSON parse...")
                        report_data = json.loads(report_data)
                        print(
                            f"Second parse successful, got {type(report_data)}")
                    except json.JSONDecodeError as e:
                        print(
                            f"Second parse failed, but continuing with string value: {e}")

                # Ensure we have a dictionary
                if not isinstance(report_data, dict):
                    raise ValueError(
                        f"Expected dictionary after parsing, got {type(report_data)}")

                print(
                    f"Successfully parsed analysis data. Keys: {list(report_data.keys())}")

            except json.JSONDecodeError as e:
                print(f"JSON decode error: {str(e)}")
                print(f"Failed JSON content: {request.analysis_data[:100]}...")
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid JSON format: {str(e)}"
                )
            except ValueError as e:
                print(f"Value error: {str(e)}")
                raise HTTPException(
                    status_code=400,
                    detail=str(e)
                )
            except Exception as e:
                print(f"Unexpected error parsing JSON: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Error processing analysis data: {str(e)}"
                )

        # If no analysis data but we have design_id, fetch from database
        elif request.design_id:
            # TODO: Implement database lookup for stored analysis results
            # This would be specific to your database implementation
            # For now, return error if not implemented
            raise HTTPException(
                status_code=501, detail="Fetching analysis by ID not yet implemented")

        else:
            raise HTTPException(
                status_code=400, detail="Either analysis_data or design_id must be provided")

        # Make sure the reports folder exists
        os.makedirs(settings.REPORTS_FOLDER, exist_ok=True)

        # Generate a unique filename
        report_filename = f"report_{uuid.uuid4().hex}_{request.file_name}"
        report_path = os.path.join(settings.REPORTS_FOLDER, report_filename)

        print(f"Generating report at path: {report_path}")

        # Generate the PDF report
        try:
            generate_pdf_report(report_data, report_path)
            print(f"Report generated successfully")
        except Exception as pdf_error:
            print(f"Error generating PDF: {str(pdf_error)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error generating PDF report: {str(pdf_error)}"
            )

        # Ensure the file exists before returning it
        if not os.path.exists(report_path):
            raise HTTPException(
                status_code=500,
                detail="Report was generated but file not found"
            )

        # Return the file as a download
        return FileResponse(
            path=report_path,
            filename=request.file_name,
            media_type="application/pdf"
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        print(f"Unexpected error in download_report: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error generating report: {str(e)}"
        )


@router.get("/analyze/url")
async def analyze_figma_url(
    request: Request,
    figma_file_key: str = Query(...,
                                description="Figma file key or URL to analyze"),
    access_token: Optional[str] = Header(
        None, description="Figma personal access token for private files"),
):
    """
    Analyze a Figma design from a URL with automatic handling for public/private files.

    - For public files: just provide the Figma URL or file key
    - For private files: also provide your Figma personal access token in the header
    """
    try:
        print("Analyzing Figma URL:", figma_file_key, access_token)
        # Extract file key if full URL was provided
        file_key = extract_file_key_from_url(figma_file_key)

        print("Extracted file key:", file_key)

        # Check if file is accessible (using cached result if available)
        is_accessible, figma_url, metadata = await check_figma_access(file_key, access_token)

        print("Figma file accessible:", is_accessible, figma_url, metadata)

        if not is_accessible:
            return JSONResponse(
                status_code=403,
                content={
                    "success": False,
                    "detail": {
                        "message": "This Figma file requires authentication",
                        "requires_token": True,
                        "error_type": "private_file"
                    }
                }
            )

        # If accessible, analyze the design
        result = await analyze_design_from_url(figma_url, file_key, metadata)

        return {
            "success": True,
            "data": result,
            "figma_metadata": metadata
        }

    except ValueError as e:
        # This is raised when the file is private and no token is provided
        return JSONResponse(
            status_code=403,
            content={
                "success": False,
                "detail": {
                    "message": str(e),
                    "requires_token": True,
                    "error_type": "private_file"
                }
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False,
                     "detail": f"Error analyzing Figma design: {str(e)}"}
        )
