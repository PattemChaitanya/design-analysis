# Design Analysis API Documentation

This document provides an overview of the API endpoints available in the Design Analysis service.

## API Base URL

The API is hosted at `/api` with the following base paths:
- Design-related endpoints: `/api/design`
- Code-related endpoints: `/api/code`

## Authentication

Some endpoints require authentication using a Figma access token for accessing private Figma files.

## Design Analysis Endpoints

### Design Routes (`/api/design`)

#### `GET /api/design/design-review`
Retrieve design review data from a Figma file.

**Parameters:**
- `figma_file_key` (required): The Figma file key to analyze

**Response:**
```json
{
  "success": true,
  "data": { /* Design data */ }
}
```

#### `GET /api/design/analyze-figma`
Analyze a Figma design using AI.

**Parameters:**
- `figma_file_key` (required): The Figma file key to analyze
- `access_token` (optional): Figma personal access token for private files

**Response:**
```json
{
  "success": true,
  "issues": [ /* List of design issues */ ],
  "suggestions": [ /* List of design suggestions */ ],
  "annotated_image": "image_url"
}
```

#### `POST /api/design/analyze-design`
Analyze an uploaded design file using AI.

**Parameters:**
- `file` (required): The design file to analyze (multipart/form-data)

**Response:**
```json
{
  "status": "success",
  "data": { /* Analysis results */ }
}
```

#### `POST /api/design/download-report`
Generate and download a PDF report of the design analysis.

**Request Body:**
```json
{
  "analysis_data": "json_string_of_analysis_data",
  "design_id": "optional_id_for_stored_analysis",
  "file_name": "optional_custom_filename.pdf"
}
```

**Response:**
- PDF file download

#### `GET /api/design/analyze/url`
Analyze a Figma design from a URL.

**Parameters:**
- `figma_file_key` (required): Figma file key or URL to analyze
- `access_token` (optional): Figma personal access token for private files (header)

**Response:**
```json
{
  "success": true,
  "data": { /* Analysis results */ }
}
```

### Code Review Endpoints (`/api/code`)

#### `POST /api/code/review-code`
Review code files or website URLs for issues and best practices.

**Parameters:**
- `js_file` (optional): JavaScript file to review (multipart/form-data)
- `css_file` (optional): CSS file to review (multipart/form-data)
- `html_file` (optional): HTML file to review (multipart/form-data)
- `url` (optional): Website URL to review (form field)

**Response:**
```json
{
  "success": true,
  "issues": [ /* List of code issues */ ],
  "suggestions": [ /* List of code suggestions */ ],
  "best_practices": [ /* List of best practices */ ]
}
```

### Legacy Endpoints (For Backward Compatibility)

#### `POST /api/analyze/file`
Legacy endpoint for analyzing design files.

**Parameters:**
- `file` (required): The design file to analyze (multipart/form-data)

**Response:**
```json
{
  "success": true,
  "data": { /* Analysis results */ }
}
```

#### `GET /api/analyze/url`
Legacy endpoint for analyzing designs from URLs.

**Parameters:**
- `figma_file_key` (optional): Figma file key or URL
- `url` (optional): Image URL to analyze
- `access_token` (optional): Figma access token for private files (header)

**Response:**
```json
{
  "success": true,
  "data": { /* Analysis results */ }
}
```

#### `GET /api/results/{filename}`
Retrieve a result image by filename.

**Parameters:**
- `filename` (required): Name of the result file to retrieve

**Response:**
- Image file

## File Structure

The API is located in the following directories:
- Main application: `server/app/main.py`
- Design endpoints: `server/app/api/endpoints/design.py`
- Code endpoints: `server/app/api/endpoints/code.py`

## Service Integration

The API integrates with several services:
- Figma API for retrieving design information
- AI service for analyzing designs
- PDF generator for creating reports
- File service for handling uploads 