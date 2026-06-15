from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, ListFlowable, ListItem
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing, Rect
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
import os
import io
from PIL import Image as PILImage
import requests
from datetime import datetime
import json
import tempfile


def generate_pdf_report(analysis_data, output_path):
    """
    Generate a comprehensive PDF report of the design analysis.

    Args:
        analysis_data (dict): The design analysis data
        output_path (str): Path where the PDF will be saved
    """
    # Input validation with detailed error messages
    if not analysis_data:
        raise ValueError("Analysis data is empty or None")

    print(f"Analysis data type: {type(analysis_data)}")
    if isinstance(analysis_data, dict):
        print(f"Available keys: {list(analysis_data.keys())}")
    else:
        raise ValueError(
            f"Analysis data must be a dictionary, got {type(analysis_data)}")

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    try:
        # Create a PDF document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )

        # Create styles from scratch instead of modifying the sample stylesheet
        styles = {
            'Title': ParagraphStyle(
                name='Title',
                fontName='Helvetica-Bold',
                fontSize=18,
                spaceAfter=12,
                alignment=1  # Center alignment
            ),
            'Heading': ParagraphStyle(
                name='Heading',
                fontName='Helvetica-Bold',
                fontSize=14,
                spaceBefore=12,
                spaceAfter=6
            ),
            'BodyText': ParagraphStyle(
                name='BodyText',
                fontName='Helvetica',
                fontSize=10,
                spaceAfter=6
            )
        }

        # Build the content
        story = []

        # Title
        story.append(Paragraph("Design Analysis Report", styles['Title']))
        story.append(Paragraph(
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['BodyText']))
        story.append(Spacer(1, 20))

        # Overall Score
        if 'overall_score' in analysis_data:
            story.append(Paragraph("Overall Design Score", styles['Heading']))
            try:
                score = float(analysis_data['overall_score'])
                score_percentage = int(score * 100)
                color = colors.green if score > 0.7 else colors.orange if score > 0.4 else colors.red

                # Create a score bar
                score_text = f"Score: {score_percentage}%"
                story.append(Paragraph(score_text, styles['BodyText']))

                # Add a visual representation of the score
                drawing = Drawing(400, 50)
                drawing.add(Rect(0, 0, 400, 20, fillColor=colors.lightgrey))
                drawing.add(Rect(0, 0, 400 * score, 20, fillColor=color))
                story.append(drawing)
                story.append(Spacer(1, 15))
            except (TypeError, ValueError) as e:
                print(f"Error processing overall_score: {str(e)}")
                story.append(
                    Paragraph(f"Error displaying score: {str(e)}", styles['BodyText']))
                story.append(Spacer(1, 15))

        # Text Elements Analysis
        if 'text_elements' in analysis_data and analysis_data['text_elements']:
            story.append(Paragraph("Text Elements", styles['Heading']))

            for idx, text_elem in enumerate(analysis_data['text_elements']):
                text_content = text_elem.get('text', 'Unknown text')
                confidence = text_elem.get('confidence', 0)
                font_size = text_elem.get('estimated_font_size', 0)

                text_details = f"<b>{text_content}</b> (Confidence: {int(confidence * 100)}%, Estimated Font Size: {int(font_size)}px)"
                story.append(Paragraph(text_details, styles['BodyText']))

                # Add position details if available
                if 'position' in text_elem:
                    pos = text_elem['position']
                    pos_text = f"Position: x1={pos.get('x1')}, y1={pos.get('y1')}, x2={pos.get('x2')}, y2={pos.get('y2')}"
                    story.append(Paragraph(pos_text, styles['BodyText']))

                story.append(Spacer(1, 10))

            story.append(Spacer(1, 10))

        # Layout Analysis
        if 'layout' in analysis_data:
            story.append(Paragraph("Layout Analysis", styles['Heading']))
            layout = analysis_data['layout']

            # Create a table for layout metrics
            data = [
                ["Metric", "Value"],
                ["Alignment Score",
                    f"{int(layout.get('alignment_score', 0) * 100)}%"],
                ["Spacing Score",
                    f"{int(layout.get('spacing_score', 0) * 100)}%"],
                ["Hierarchy Score",
                    f"{int(layout.get('hierarchy_score', 0) * 100)}%"],
                ["Aspect Ratio", f"{layout.get('aspect_ratio', 0):.2f}"],
                ["Follows Rule of Thirds", "Yes" if layout.get(
                    'follows_rule_of_thirds', False) else "No"]
            ]

            t = Table(data, colWidths=[200, 200])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))

            story.append(t)
            story.append(Spacer(1, 15))

        # Color Analysis
        if 'colors' in analysis_data and analysis_data['colors']:
            story.append(Paragraph("Color Analysis", styles['Heading']))

            # Dominant Colors
            if 'dominant_colors' in analysis_data['colors'] and analysis_data['colors']['dominant_colors']:
                story.append(Paragraph("Dominant Colors:", styles['BodyText']))

                # Create a pie chart for color distribution
                drawing = Drawing(400, 200)
                pie = Pie()
                pie.x = 150
                pie.y = 50
                pie.width = 150
                pie.height = 150

                data = []
                labels = []

                for color_data in analysis_data['colors']['dominant_colors']:
                    rgb = color_data.get('color', [0, 0, 0])
                    percentage = color_data.get('percentage', 0)

                    data.append(percentage * 100)
                    r, g, b = [int(c) for c in rgb]
                    hex_color = f"#{r:02x}{g:02x}{b:02x}"
                    labels.append(f"{hex_color} ({int(percentage * 100)}%)")

                pie.data = data
                pie.labels = labels
                drawing.add(pie)
                story.append(drawing)

            # Color Metrics
            if 'color_metrics' in analysis_data['colors']:
                metrics = analysis_data['colors']['color_metrics']
                color_data = [
                    ["Metric", "Value"],
                    ["Average Saturation",
                        f"{int(metrics.get('avg_saturation', 0))}"],
                    ["Average Brightness",
                        f"{int(metrics.get('avg_brightness', 0))}"],
                    ["Color Temperature",
                        f"{metrics.get('color_temperature', 0):.2f}"],
                    ["Harmony Score",
                        f"{int(metrics.get('harmony_score', 0) * 100)}%"]
                ]

                t = Table(color_data, colWidths=[200, 200])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
                    ('TEXTCOLOR', (0, 0), (1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))

                story.append(Spacer(1, 10))
                story.append(t)

            # Color Scheme
            if 'color_scheme' in analysis_data['colors']:
                story.append(Spacer(1, 10))
                scheme = analysis_data['colors']['color_scheme']
                story.append(
                    Paragraph(f"Color Scheme: <b>{scheme}</b>", styles['BodyText']))

            # Color Distribution
            if 'distribution' in analysis_data['colors']:
                dist = analysis_data['colors']['distribution']
                balanced = "Yes" if dist.get('balanced', False) else "No"
                contrast = dist.get('contrast_level', 0)

                story.append(
                    Paragraph(f"Balanced Distribution: <b>{balanced}</b>", styles['BodyText']))
                story.append(
                    Paragraph(f"Contrast Level: <b>{contrast:.2f}</b>", styles['BodyText']))

            story.append(Spacer(1, 15))

        # Accessibility Analysis
        if 'accessibility' in analysis_data:
            story.append(
                Paragraph("Accessibility Analysis", styles['Heading']))

            acc = analysis_data['accessibility']
            contrast_ratio = acc.get('contrast_ratio', 0)
            color_blind_friendly = "Yes" if acc.get(
                'color_blindness_friendly', False) else "No"

            story.append(
                Paragraph(f"Contrast Ratio: <b>{contrast_ratio:.2f}</b>", styles['BodyText']))
            if contrast_ratio < 3:
                story.append(Paragraph(
                    "<font color='red'><b>Warning:</b> Contrast ratio is below recommended minimum (4.5:1)</font>", styles['BodyText']))

            story.append(Paragraph(
                f"Color Blindness Friendly: <b>{color_blind_friendly}</b>", styles['BodyText']))

            # Text Readability Issues
            if 'text_readability' in acc and 'contrast_issues' in acc['text_readability'] and acc['text_readability']['contrast_issues']:
                story.append(Spacer(1, 10))
                story.append(
                    Paragraph("Text Contrast Issues:", styles['BodyText']))

                issues_list = []
                for issue in acc['text_readability']['contrast_issues']:
                    text = issue.get('text', '')
                    contrast = issue.get('contrast_ratio', 0)
                    severity = issue.get('severity', 'unknown')

                    issue_text = f"Text \"{text}\" has contrast ratio of {contrast:.2f} ({severity} severity)"
                    issues_list.append(
                        ListItem(Paragraph(issue_text, styles['BodyText'])))

                story.append(ListFlowable(issues_list, bulletType='bullet'))

            story.append(Spacer(1, 15))

        # Dimensions
        if 'dimensions' in analysis_data:
            story.append(Paragraph("Dimensions", styles['Heading']))
            width = analysis_data['dimensions'].get('width', 0)
            height = analysis_data['dimensions'].get('height', 0)

            story.append(Paragraph(f"Width: {width}px", styles['BodyText']))
            story.append(Paragraph(f"Height: {height}px", styles['BodyText']))
            story.append(
                Paragraph(f"Aspect Ratio: {width/height:.2f}", styles['BodyText']))

            story.append(Spacer(1, 15))

        # Suggestions
        if 'suggestions' in analysis_data and analysis_data['suggestions']:
            story.append(Paragraph("Suggestions", styles['Heading']))

            suggestions_list = []
            for suggestion in analysis_data['suggestions']:
                if isinstance(suggestion, dict):
                    # Structured suggestion: {issue, suggestion, priority, specific_actions}
                    issue = suggestion.get('issue') or suggestion.get(
                        'suggestion', 'Suggestion')
                    recommendation = suggestion.get('suggestion', '')
                    priority = suggestion.get('priority', '')

                    header = f"<b>{issue}</b>"
                    if priority:
                        header += f" ({priority} priority)"
                    if recommendation and recommendation != issue:
                        header += f": {recommendation}"

                    suggestions_list.append(
                        ListItem(Paragraph(header, styles['BodyText'])))
                    for action in suggestion.get('specific_actions', []):
                        suggestions_list.append(
                            ListItem(Paragraph(str(action), styles['BodyText'])))
                else:
                    suggestions_list.append(
                        ListItem(Paragraph(str(suggestion), styles['BodyText'])))

            if suggestions_list:
                story.append(ListFlowable(
                    suggestions_list, bulletType='bullet'))
            else:
                story.append(
                    Paragraph("No suggestions. The design looks good!", styles['BodyText']))

        # Build the PDF document with error handling
        try:
            doc.build(story)
            print(f"PDF document built successfully at: {output_path}")
            return output_path
        except Exception as e:
            print(f"Error building PDF document: {str(e)}")
            import traceback
            traceback.print_exc()
            raise RuntimeError(f"Error building PDF document: {str(e)}")
    except Exception as e:
        print(f"Unexpected error in generate_pdf_report: {str(e)}")
        import traceback
        traceback.print_exc()
        raise


def download_image(image_url, output_path=None):
    """
    Download an image from a URL and save it to a local file.
    If output_path is None, a temporary file will be created.

    Returns the path to the downloaded image.
    """
    if not output_path:
        # Create a temporary file with .jpg extension
        fd, output_path = tempfile.mkstemp(suffix='.jpg')
        os.close(fd)

    response = requests.get(image_url, stream=True)
    response.raise_for_status()

    with open(output_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    return output_path
