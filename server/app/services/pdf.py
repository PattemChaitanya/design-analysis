from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from database import SessionLocal, ReviewHistory


def generate_pdf(figma_file_key):
    """
    Generates a PDF report for a given Figma file key.
    """
    db = SessionLocal()
    entry = db.query(ReviewHistory).filter(
        ReviewHistory.figma_file_key == figma_file_key).first()
    db.close()

    if not entry:
        return None

    pdf_filename = f"review_report_{figma_file_key}.pdf"
    c = canvas.Canvas(pdf_filename, pagesize=letter)
    width, height = letter

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 50, "Figma Design Review Report")

    # File Key
    c.setFont("Helvetica", 12)
    c.drawString(100, height - 80, f"Figma File Key: {entry.figma_file_key}")

    # Issues
    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, height - 120, "Detected Issues:")

    c.setFont("Helvetica", 12)
    issues = entry.detected_issues.split("; ")
    y_pos = height - 140
    for issue in issues:
        c.drawString(120, y_pos, f"- {issue}")
        y_pos -= 20

    # Suggestions
    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, y_pos - 20, "Suggested Fixes:")
    c.setFont("Helvetica", 12)
    c.drawString(120, y_pos - 40, entry.suggestions)

    # Annotated Image
    if entry.annotated_image_path:
        img_path = entry.annotated_image_path
        img_reader = ImageReader(img_path)
        c.drawImage(img_reader, 100, y_pos - 250, width=400, height=200)

    c.save()
    return pdf_filename
