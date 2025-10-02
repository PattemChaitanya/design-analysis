# Design Analysis Server

This server provides API endpoints for analyzing design files (images, Figma files) and generating detailed reports.

## Features

- Upload and analyze design files (PNG, JPG, etc.)
- Direct Figma integration for analyzing Figma designs
- Website code analysis (HTML, CSS, JS)
- PDF report generation with detailed metrics and visualizations
- API for client integration

## Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Create a `.env` file based on `.env.example`

## PDF Report Generation

The server includes capabilities to generate comprehensive PDF reports of design analyses. These reports include:

- Overall design score
- Text element analysis
- Layout metrics
- Color analysis with visualizations
- Accessibility evaluation
- Dimensions and proportions
- Suggestions for improvement

To use this feature:
1. Make sure ReportLab is installed (`pip install reportlab`)
2. Use the `/api/design/download-report` endpoint
3. Provide analysis data in the request body

## API Endpoints

### Design Analysis

- `POST /api/analyze/file` - Upload and analyze a design file
- `GET /api/analyze/url` - Analyze a design from a URL (Figma)
- `POST /api/analyze-website` - Analyze website files
- `POST /api/design/download-report` - Generate and download a PDF report

### Parameters

#### File Upload
- `file`: The design file to analyze

#### URL Analysis
- `figma_file_key`: Figma file key
- `access_token`: (Optional) Figma access token for private files

#### Report Generation
- `analysis_data`: JSON string containing analysis results
- `design_id`: (Optional) ID of a previously analyzed design
- `file_name`: (Optional) Name for the PDF file

### Figma Design Analysis

#### Analyze Figma Design from URL or File Key

```
GET /api/analyze/url
```

Analyzes a Figma design either from a complete URL or a file key.

**Query Parameters:**

- `figma_file_key` (required): Either a complete Figma URL (e.g., https://www.figma.com/file/abcdefg123456/MyDesign) or just the file key

**Headers:**

- `access_token` (optional): Figma personal access token for private files

**Response:**

```json
{
  "success": true,
  "file_info": {
    "name": "My Design",
    "lastModified": "2024-04-03T12:00:00Z",
    "version": "123"
  },
  "ui_components": [...],
  "text_elements": [...],
  "layout": {...},
  "colors": [...],
  "accessibility": {...},
  "suggestions": [...]
}
```

**Error Responses:**

- `403 Forbidden`: The Figma file is private and requires an access token
- `404 Not Found`: No design frames found in the Figma file
- `500 Internal Server Error`: Server processing error

### Configuration

To use the Figma API, you need to add a Figma access token to your `.env` file:

```
FIGMA_ACCESS_TOKEN=your_figma_token_here
```

This token is only needed for server-side testing. When the client app calls the API, it will provide its own token for private files.

## Development

1. Start the server in development mode:
   ```bash
   uvicorn app.main:app --reload
   ```
2. Access the API documentation at `http://localhost:8000/docs`

## Database

The app uses SQLite for storing analysis results. The database is automatically created on first run.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 