import cv2
import numpy as np
import requests
from PIL import Image
import os
import json
from typing import Dict, List, Any
from colorsys import rgb_to_hsv
from ..db.database import SessionLocal, ReviewHistory
import io
import traceback
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor
from ..core.config import settings

# Initialize models lazily
_reader = None
_yolo_model = None

# Single-worker pool so heavy CV/ML work runs off the event loop while staying
# serialized — the shared YOLO/OCR models are not safe for concurrent inference.
_analysis_executor = ThreadPoolExecutor(max_workers=1)


def get_reader():
    global _reader
    if _reader is None:
        # Imported lazily so the Torch/EasyOCR stack only loads on first OCR call
        import easyocr
        _reader = easyocr.Reader(['en'])
    return _reader


def get_yolo_model():
    global _yolo_model
    if _yolo_model is None:
        # Imported lazily so Ultralytics/Torch only loads on first detection call
        from ultralytics import YOLO
        _yolo_model = YOLO('yolov8n.pt')
    return _yolo_model


def convert_numpy_types(obj: Any) -> Any:
    """Convert numpy types to native Python types for JSON serialization."""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    return obj


def analyze_design(input_path, url_mode=False):
    """
    Analyze a design using AI and return the analysis results.

    Args:
        input_path: Either a file path to the design image or a URL to the image
        url_mode: Boolean indicating if input_path is a URL

    Returns:
        Dictionary containing the analysis results
    """
    try:
        # Handle both file paths and URLs
        if url_mode:
            # If input is a URL, download the image
            response = requests.get(input_path, timeout=30)
            response.raise_for_status()
            img_data = io.BytesIO(response.content)

            # Save the image temporarily to use with OpenCV
            temp_image_path = os.path.join(
                settings.TEMP_FOLDER, f"temp_image_{uuid.uuid4()}.png")
            os.makedirs(settings.TEMP_FOLDER, exist_ok=True)

            # Convert to OpenCV format and save
            img = Image.open(img_data)
            img.save(temp_image_path)

            # Use the temporary file path for further processing
            image_path_to_use = temp_image_path
        else:
            # If input is a file path, use it directly
            image_path_to_use = input_path

        # Load image with OpenCV for processing
        image = cv2.imread(image_path_to_use)
        if image is None:
            raise ValueError("Failed to load image")

        # Store original image dimensions
        original_height, original_width = image.shape[:2]

        # 1. Detect UI Components using YOLO
        ui_components = detect_ui_components(image)

        # 2. Extract text using OCR
        text_elements = extract_text(image)

        # 3. Analyze layout and composition
        layout_analysis = analyze_layout(image, ui_components)

        # 4. Color analysis
        color_analysis = analyze_colors(image)

        # 5. Accessibility checks
        accessibility_results = check_accessibility(image, text_elements)

        # 6. Generate suggestions
        suggestions = generate_suggestions(
            image,
            ui_components,
            text_elements,
            layout_analysis,
            color_analysis,
            accessibility_results
        )

        # Create annotated image
        annotated_image = annotate_design(
            image_path_to_use,
            {
                "ui_components": ui_components,
                "text_elements": text_elements,
                "layout_issues": layout_analysis,
                "accessibility_issues": accessibility_results
            }
        )

        # Combine all analyses into structured results
        results = {
            "ui_components": ui_components,
            "text_elements": text_elements,
            "layout": layout_analysis,
            "colors": color_analysis,
            "accessibility": accessibility_results,
            "suggestions": suggestions,
            "dimensions": {
                "width": int(original_width),
                "height": int(original_height)
            }
        }

        # Calculate overall score
        results["overall_score"] = calculate_overall_score(results)

        # Convert all numpy types to native Python types
        results = convert_numpy_types(results)

        # Clean up temporary file if we created one
        if url_mode and os.path.exists(temp_image_path):
            try:
                os.remove(temp_image_path)
            except Exception as e:
                print(f"Warning: Failed to remove temporary file: {e}")

        return results

    except Exception as e:
        print(f"Error analyzing design: {str(e)}")
        traceback.print_exc()
        return {
            "error": str(e),
            "success": False
        }


async def analyze_design_async(input_path, url_mode=False) -> Dict[str, Any]:
    """
    Async wrapper around :func:`analyze_design`.

    Runs the blocking, CPU/GPU-heavy analysis in a dedicated single-worker
    thread pool so it does not block the FastAPI event loop.
    """
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _analysis_executor, analyze_design, input_path, url_mode)


def detect_ui_components(image: np.ndarray) -> List[Dict[str, Any]]:
    """Detect UI components using YOLO model."""
    try:
        # Run YOLO detection
        results = get_yolo_model()(image)

        components = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = box.conf[0].cpu().numpy()
                class_id = box.cls[0].cpu().numpy()

                component = {
                    "type": get_yolo_model().names[int(class_id)],
                    "position": {
                        "x1": int(x1),
                        "y1": int(y1),
                        "x2": int(x2),
                        "y2": int(y2)
                    },
                    "confidence": float(confidence)
                }
                components.append(component)

        return components
    except Exception as e:
        print(f"Error in detect_ui_components: {str(e)}")
        return []


def extract_text(image: np.ndarray) -> List[Dict[str, Any]]:
    """Extract text from image using EasyOCR with confidence filtering."""
    try:
        results = get_reader().readtext(image)
        text_elements = []

        # Set minimum confidence threshold
        MIN_CONFIDENCE = 0.5

        for (bbox, text, prob) in results:
            # Skip low confidence detections
            if prob < MIN_CONFIDENCE:
                continue

            # Calculate font size estimation based on bounding box height
            font_height = bbox[2][1] - bbox[0][1]

            # Skip if font size is too small (likely noise)
            if font_height < 10:  # minimum 10px height
                continue

            text_element = {
                "text": text,
                "confidence": float(prob),  # Ensure float type
                "position": {
                    "x1": int(bbox[0][0]),
                    "y1": int(bbox[0][1]),
                    "x2": int(bbox[2][0]),
                    "y2": int(bbox[2][1])
                },
                "estimated_font_size": float(font_height)  # Ensure float type
            }
            text_elements.append(text_element)

        return text_elements
    except Exception as e:
        print(f"Error in extract_text: {str(e)}")
        return []


def analyze_layout(image: np.ndarray, ui_components: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze layout and composition of the design."""
    try:
        height, width = image.shape[:2]

        # Calculate alignment scores
        alignment_score = check_alignment(ui_components)

        # Check spacing consistency
        spacing_score = check_spacing(ui_components)

        # Analyze visual hierarchy
        hierarchy_score = analyze_hierarchy(ui_components)

        return {
            "alignment_score": alignment_score,
            "spacing_score": spacing_score,
            "hierarchy_score": hierarchy_score,
            "aspect_ratio": width / height,
            "follows_rule_of_thirds": check_rule_of_thirds(ui_components, height, width)
        }
    except Exception as e:
        print(f"Error in analyze_layout: {str(e)}")
        return {}


def check_alignment(components: List[Dict[str, Any]]) -> float:
    """Check alignment of UI components."""
    try:
        if not components:
            return 1.0

        # Extract x-coordinates of all components
        x_coords = [comp["position"]["x1"] for comp in components]

        # Calculate standard deviation of x-coordinates
        std_dev = np.std(x_coords)

        # Convert to a score (lower deviation = better alignment)
        return max(0, 1 - (std_dev / 100))
    except Exception as e:
        print(f"Error in check_alignment: {str(e)}")
        return 0.5


def check_spacing(components: List[Dict[str, Any]]) -> float:
    """Check spacing consistency between components."""
    try:
        if len(components) < 2:
            return 1.0

        # Calculate vertical spaces between components
        spaces = []
        sorted_components = sorted(
            components, key=lambda x: x["position"]["y1"])

        for i in range(len(sorted_components) - 1):
            space = sorted_components[i + 1]["position"]["y1"] - \
                sorted_components[i]["position"]["y2"]
            spaces.append(space)

        # Calculate consistency score based on standard deviation
        std_dev = np.std(spaces) if spaces else 0
        return max(0, 1 - (std_dev / 50))
    except Exception as e:
        print(f"Error in check_spacing: {str(e)}")
        return 0.5


def analyze_hierarchy(components: List[Dict[str, Any]]) -> float:
    """Analyze visual hierarchy of components."""
    try:
        if not components:
            return 1.0

        # Simple scoring based on component types and positions
        score = 0.8  # Default good score
        return score
    except Exception as e:
        print(f"Error in analyze_hierarchy: {str(e)}")
        return 0.5


def generate_suggestions(
    image: np.ndarray,
    ui_components: List[Dict[str, Any]],
    text_elements: List[Dict[str, Any]],
    layout: Dict[str, Any],
    colors: Dict[str, Any],
    accessibility: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Generate context-aware design improvement suggestions.
    """
    try:
        suggestions = []

        # Detect content type for context-aware suggestions
        content_type = detect_content_type(
            image, ui_components) if image is not None else "mixed"

        # Layout suggestions (only for UI content)
        if content_type in ["ui", "mixed"] and layout.get("alignment_score", 0) < 0.7:
            suggestions.append({
                "category": "layout",
                "priority": "high",
                "issue": "Poor component alignment",
                "suggestion": "Improve UI element alignment",
                "specific_actions": [
                    "Use a grid system for consistent spacing",
                    "Align text elements to a baseline grid",
                    f"Current alignment score: {layout.get('alignment_score', 0):.2f}"
                ]
            })

        # Accessibility suggestions (prioritize text content)
        if text_elements:
            contrast_ratio = accessibility.get("contrast_ratio", 0)
            if contrast_ratio < 4.5:
                suggestions.append({
                    "category": "accessibility",
                    "priority": "high",
                    "issue": "Text contrast needs improvement",
                    "suggestion": "Enhance text visibility",
                    "specific_actions": [
                        f"Current contrast ratio: {contrast_ratio:.2f}",
                        "Increase contrast between text and background",
                        "Consider using darker text or lighter background"
                    ]
                })

        # Color suggestions (context-aware)
        if content_type != "illustration":  # Skip for illustrations
            color_metrics = colors.get("color_metrics", {})
            if color_metrics.get("harmony_score", 0) < 0.6:
                suggestions.append({
                    "category": "color",
                    "priority": "medium",
                    "issue": "Color harmony could be improved",
                    "suggestion": "Enhance color scheme coherence",
                    "specific_actions": [
                        "Use a complementary color palette",
                        "Maintain consistent color temperature",
                        "Consider using a color wheel for selection"
                    ]
                })

        return suggestions
    except Exception as e:
        print(f"Error in generate_suggestions: {str(e)}")
        return []


def save_analysis_results(image_path: str, results: Dict[str, Any]) -> None:
    """Save analysis results to database."""
    try:
        db = SessionLocal()
        review = ReviewHistory(
            file_path=image_path,
            review_type="design",
            results=json.dumps(results)
        )
        db.add(review)
        db.commit()
    except Exception as e:
        print(f"Error saving to database: {str(e)}")
    finally:
        db.close()


def analyze_colors(image: np.ndarray) -> Dict[str, Any]:
    """
    Analyze color scheme including:
    1. Dominant colors extraction
    2. Color harmony analysis
    3. Color distribution
    4. Color temperature
    5. Saturation and brightness metrics
    """
    try:
        # Convert to RGB and HSV color spaces
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image_hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # Reshape for analysis
        pixels_rgb = image_rgb.reshape(-1, 3)
        pixels_hsv = image_hsv.reshape(-1, 3)

        # Get dominant colors using K-means clustering
        n_colors = 5
        criteria = (cv2.TERM_CRITERIA_EPS +
                    cv2.TERM_CRITERIA_MAX_ITER, 200, .1)
        flags = cv2.KMEANS_RANDOM_CENTERS
        _, labels, palette = cv2.kmeans(np.float32(
            pixels_rgb), n_colors, None, criteria, 10, flags)

        # Calculate color percentages
        unique_labels, counts = np.unique(labels, return_counts=True)
        percentages = counts / len(labels)

        # Get dominant colors with their percentages
        dominant_colors = [
            {
                "color": palette[i].tolist(),
                "percentage": float(percentages[i])
            }
            for i in range(len(palette))
        ]

        # Calculate average saturation and brightness
        avg_saturation = np.mean(pixels_hsv[:, 1])
        avg_brightness = np.mean(pixels_hsv[:, 2])

        # Calculate color temperature (warm vs cool)
        r, g, b = np.mean(pixels_rgb, axis=0)
        color_temp = (r + g) / (2 * b) if b > 0 else 1.0

        # Check color harmony
        harmony_score = check_color_harmony(dominant_colors)

        return {
            "dominant_colors": dominant_colors,
            "color_metrics": {
                "avg_saturation": float(avg_saturation),
                "avg_brightness": float(avg_brightness),
                "color_temperature": float(color_temp),
                "harmony_score": harmony_score
            },
            "color_scheme": identify_color_scheme(dominant_colors),
            "distribution": {
                "balanced": is_color_distribution_balanced(percentages),
                "contrast_level": calculate_color_contrast(dominant_colors)
            }
        }
    except Exception as e:
        print(f"Error in analyze_colors: {str(e)}")
        return {
            "error": str(e),
            "dominant_colors": [],
            "color_metrics": {},
            "color_scheme": "unknown",
            "distribution": {}
        }


def analyze_text(image):
    """Analyze text in design."""
    try:
        # Convert to grayscale for text detection
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        return {
            "text_present": detect_text(gray),
            "text_readability": check_text_readability(gray)
        }
    except Exception as e:
        return {"error": str(e)}


def check_accessibility(image: np.ndarray, text_elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Improved accessibility analysis with better contrast calculation and content-aware scoring.
    """
    try:
        results = {
            "contrast_ratio": 0.0,
            "color_blindness_friendly": True,
            "text_readability": {
                "font_sizes": [],
                "contrast_issues": [],
                "readability_score": 0.0
            }
        }

        # Convert image to RGB for analysis
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Calculate overall contrast ratio with improved method
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        # Use percentile instead of min/max to avoid outliers
        light = np.percentile(gray, 90)
        dark = np.percentile(gray, 10)
        # Add 1 to avoid division by zero
        contrast_ratio = (light + 1) / (dark + 1)
        results["contrast_ratio"] = float(contrast_ratio)

        # Analyze text elements with improved contrast calculation
        if text_elements:
            font_sizes = []
            contrast_issues = []

            for element in text_elements:
                # Only analyze high-confidence text
                if element["confidence"] < 0.5:
                    continue

                # Get text region
                x1, y1 = element["position"]["x1"], element["position"]["y1"]
                x2, y2 = element["position"]["x2"], element["position"]["y2"]

                # Add padding to text region for better context
                padding = 5
                y1 = max(0, y1 - padding)
                y2 = min(image.shape[0], y2 + padding)
                x1 = max(0, x1 - padding)
                x2 = min(image.shape[1], x2 + padding)

                # Extract text region from image
                text_region = image_rgb[y1:y2, x1:x2]
                if text_region.size > 0:
                    # Calculate local contrast with improved method
                    local_contrast = calculate_local_contrast(text_region)

                    # Adjust contrast threshold based on font size
                    font_size = element["estimated_font_size"]
                    min_contrast = 3.0 if font_size > 18 else 4.5  # WCAG guidelines

                    if local_contrast < min_contrast:
                        contrast_issues.append({
                            "text": element["text"],
                            "contrast_ratio": float(local_contrast),
                            "position": element["position"],
                            "severity": "high" if local_contrast < min_contrast * 0.7 else "medium"
                        })

                # Store font size
                font_sizes.append(element["estimated_font_size"])

            # Calculate improved readability score
            readability_score = calculate_readability_score(
                font_sizes, contrast_issues)

            results["text_readability"] = {
                "font_sizes": font_sizes,
                "contrast_issues": contrast_issues,
                "readability_score": readability_score
            }

        # Check color blindness considerations
        results["color_blindness_friendly"] = check_color_blindness_friendly(
            image_rgb)

        return results

    except Exception as e:
        print(f"Error in check_accessibility: {str(e)}")
        return {
            "contrast_ratio": 0.0,
            "color_blindness_friendly": False,
            "text_readability": {
                "font_sizes": [],
                "contrast_issues": [],
                "readability_score": 0.0
            },
            "error": str(e)
        }


def calculate_overall_score(results: Dict[str, Any]) -> float:
    """Calculate overall design score based on all metrics."""
    try:
        scores = []

        # Layout score (30%)
        if "layout" in results:
            layout_score = sum([
                results["layout"].get("alignment_score", 0),
                results["layout"].get("spacing_score", 0),
                results["layout"].get("hierarchy_score", 0)
            ]) / 3
            scores.append(layout_score * 0.3)

        # Color score (20%)
        if "colors" in results and "color_metrics" in results["colors"]:
            color_score = results["colors"]["color_metrics"].get(
                "harmony_score", 0)
            scores.append(color_score * 0.2)

        # Accessibility score (30%)
        if "accessibility" in results:
            access_score = min(1.0, results["accessibility"].get(
                "contrast_ratio", 0) / 21)
            if "text_readability" in results["accessibility"]:
                access_score = (
                    access_score + results["accessibility"]["text_readability"].get("readability_score", 0)) / 2
            scores.append(access_score * 0.3)

        # Component detection confidence (20%)
        if "ui_components" in results:
            conf_scores = [comp.get("confidence", 0)
                           for comp in results["ui_components"]]
            comp_score = sum(conf_scores) / \
                len(conf_scores) if conf_scores else 0
            scores.append(comp_score * 0.2)

        return sum(scores) if scores else 0.0
    except Exception as e:
        print(f"Error in calculate_overall_score: {str(e)}")
        return 0.0

# Helper functions (implement these based on your needs)


def check_rule_of_thirds(image, third_h, third_w):
    return True  # Placeholder


def get_dominant_colors(pixels):
    return []  # Placeholder


def check_color_harmony(colors: List[Dict[str, Any]]) -> float:
    """Calculate color harmony score based on color theory principles."""
    try:
        if not colors:
            return 0.0

        # Convert RGB colors to HSV for better harmony analysis
        hsv_colors = []
        for color in colors:
            rgb = np.array(color["color"]) / 255.0
            hsv = rgb_to_hsv(rgb[0], rgb[1], rgb[2])
            hsv_colors.append(hsv)

        # Calculate harmony based on hue differences
        harmony_score = 0.0
        for i in range(len(hsv_colors)):
            for j in range(i + 1, len(hsv_colors)):
                hue_diff = abs(hsv_colors[i][0] - hsv_colors[j][0])
                # Perfect harmony at complementary colors (180 degrees)
                harmony_score += 1.0 - min(abs(hue_diff - 0.5), abs(hue_diff))

        return min(1.0, harmony_score / (len(colors) * (len(colors) - 1) / 2))
    except Exception as e:
        print(f"Error in check_color_harmony: {str(e)}")
        return 0.5


def identify_color_scheme(colors: List[Dict[str, Any]]) -> str:
    """Identify the color scheme type based on dominant colors."""
    try:
        if not colors:
            return "unknown"

        # Convert to HSV for better analysis
        hsv_colors = []
        for color in colors:
            rgb = np.array(color["color"]) / 255.0
            hsv = rgb_to_hsv(rgb[0], rgb[1], rgb[2])
            hsv_colors.append(hsv)

        # Sort by hue
        hues = [hsv[0] for hsv in hsv_colors]
        hue_diffs = [abs(hues[i] - hues[i-1]) for i in range(1, len(hues))]

        if max(hue_diffs) > 0.4:
            return "complementary"
        elif max(hue_diffs) < 0.1:
            return "monochromatic"
        elif 0.1 <= max(hue_diffs) <= 0.2:
            return "analogous"
        else:
            return "triadic"
    except Exception as e:
        print(f"Error in identify_color_scheme: {str(e)}")
        return "unknown"


def detect_text(gray_image):
    return True  # Placeholder


def check_text_readability(gray_image):
    return True  # Placeholder


def calculate_contrast_ratio(image):
    return 4.5  # Placeholder


def check_color_blindness_friendly(image_rgb: np.ndarray) -> bool:
    """Check if the design is color-blindness friendly."""
    try:
        # Convert to protanopia simulation (red-blind)
        protanopia = simulate_color_blindness(image_rgb, "protanopia")

        # Convert to deuteranopia simulation (green-blind)
        deuteranopia = simulate_color_blindness(image_rgb, "deuteranopia")

        # Calculate difference between original and simulated images
        diff_p = np.mean(np.abs(image_rgb - protanopia))
        diff_d = np.mean(np.abs(image_rgb - deuteranopia))

        # If the differences are too small, the design might not be distinguishable
        result = diff_p > 20 and diff_d > 20
        return bool(result)  # Convert numpy.bool_ to Python bool
    except Exception as e:
        print(f"Error in check_color_blindness_friendly: {str(e)}")
        return False


def simulate_color_blindness(image_rgb: np.ndarray, condition: str) -> np.ndarray:
    """Simulate color blindness conditions."""
    try:
        # Conversion matrices for different types of color blindness
        matrices = {
            "protanopia": np.array([
                [0.567, 0.433, 0],
                [0.558, 0.442, 0],
                [0, 0.242, 0.758]
            ]),
            "deuteranopia": np.array([
                [0.625, 0.375, 0],
                [0.7, 0.3, 0],
                [0, 0.3, 0.7]
            ])
        }

        if condition not in matrices:
            return image_rgb

        # Reshape image to 2D array of pixels
        pixels = image_rgb.reshape(-1, 3)

        # Apply color blindness simulation matrix
        simulated = np.dot(pixels, matrices[condition].T)

        # Reshape back to original image shape
        return simulated.reshape(image_rgb.shape)
    except Exception as e:
        print(f"Error in simulate_color_blindness: {str(e)}")
        return image_rgb


def is_color_distribution_balanced(percentages: np.ndarray) -> bool:
    """Check if color distribution is balanced."""
    try:
        # Calculate standard deviation of color percentages
        std_dev = np.std(percentages)

        # If standard deviation is too high, colors are not well-distributed
        result = std_dev < 0.2
        return bool(result)  # Convert numpy.bool_ to Python bool
    except Exception as e:
        print(f"Error in is_color_distribution_balanced: {str(e)}")
        return False


def calculate_color_contrast(colors: List[Dict[str, Any]]) -> float:
    """Calculate contrast level between dominant colors."""
    try:
        if len(colors) < 2:
            return 0.0

        # Calculate contrast between each pair of colors
        contrasts = []
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                color1 = np.array(colors[i]["color"])
                color2 = np.array(colors[j]["color"])

                # Calculate relative luminance
                l1 = calculate_relative_luminance(color1)
                l2 = calculate_relative_luminance(color2)

                # WCAG contrast ratio formula
                contrast = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
                contrasts.append(contrast)

        return max(contrasts) if contrasts else 0.0
    except Exception as e:
        print(f"Error in calculate_color_contrast: {str(e)}")
        return 0.0


def calculate_relative_luminance(rgb: np.ndarray) -> float:
    """Calculate relative luminance of an RGB color according to WCAG 2.0."""
    try:
        # Normalize RGB values
        rgb = rgb / 255.0

        # Convert to linear RGB
        rgb_linear = np.where(rgb <= 0.03928,
                              rgb / 12.92,
                              ((rgb + 0.055) / 1.055) ** 2.4)

        # Calculate luminance using WCAG coefficients
        return np.dot(rgb_linear, [0.2126, 0.7152, 0.0722])
    except Exception as e:
        print(f"Error in calculate_relative_luminance: {str(e)}")
        return 0.0


def annotate_design(image_path: str, analysis_results: Dict[str, Any]) -> str:
    """
    Create an annotated version of the design highlighting issues and components.
    Returns the path to the annotated image.
    """
    try:
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError("Failed to load image")

        # Create a copy for annotation
        annotated = image.copy()

        # Define colors for different types of annotations
        colors = {
            "ui_component": (0, 255, 0),    # Green
            "text": (255, 0, 0),           # Red
            "layout_issue": (0, 0, 255),    # Blue
            "contrast_issue": (255, 165, 0)  # Orange
        }

        # Draw UI components
        if "ui_components" in analysis_results:
            for comp in analysis_results["ui_components"]:
                pos = comp["position"]
                cv2.rectangle(annotated,
                              (pos["x1"], pos["y1"]),
                              (pos["x2"], pos["y2"]),
                              colors["ui_component"], 2)
                cv2.putText(annotated,
                            comp["type"],
                            (pos["x1"], pos["y1"] - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                            colors["ui_component"], 1)

        # Draw text elements
        if "text_elements" in analysis_results:
            for text in analysis_results["text_elements"]:
                pos = text["position"]
                cv2.rectangle(annotated,
                              (pos["x1"], pos["y1"]),
                              (pos["x2"], pos["y2"]),
                              colors["text"], 2)

        # Draw layout issues
        if "layout_issues" in analysis_results:
            for issue in analysis_results.get("layout_issues", []):
                if "position" in issue:
                    pos = issue["position"]
                    cv2.rectangle(annotated,
                                  (pos["x1"], pos["y1"]),
                                  (pos["x2"], pos["y2"]),
                                  colors["layout_issue"], 2)
                    cv2.putText(annotated,
                                issue.get("type", "Layout Issue"),
                                (pos["x1"], pos["y1"] - 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                                colors["layout_issue"], 1)

        # Draw accessibility issues
        if "accessibility_issues" in analysis_results:
            for issue in analysis_results["accessibility_issues"].get("text_readability", {}).get("contrast_issues", []):
                if "position" in issue:
                    pos = issue["position"]
                    cv2.rectangle(annotated,
                                  (pos["x1"], pos["y1"]),
                                  (pos["x2"], pos["y2"]),
                                  colors["contrast_issue"], 2)
                    cv2.putText(annotated,
                                "Contrast Issue",
                                (pos["x1"], pos["y1"] - 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                                colors["contrast_issue"], 1)

        # Save annotated image
        output_path = os.path.join(os.path.dirname(
            image_path), "annotated_design.png")
        cv2.imwrite(output_path, annotated)

        return output_path
    except Exception as e:
        print(f"Error in annotate_design: {str(e)}")
        return image_path  # Return original image path on error


def save_review_history(figma_file_key, issues, suggestions, image_path):
    """
    Saves the design analysis results in the database.
    """
    db = SessionLocal()
    review_entry = ReviewHistory(
        figma_file_key=figma_file_key,
        detected_issues="; ".join(issues),
        suggestions=suggestions,
        annotated_image_path=image_path
    )
    db.add(review_entry)
    db.commit()
    db.close()


async def analyze_design_from_url(
    image_url: str,
    file_key: str = None,
    metadata: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    Analyze design from a URL.
    Downloads the image and runs the analysis pipeline.

    ``file_key`` and ``metadata`` are accepted for caller compatibility (e.g. the
    Figma flow) and are not required by the image analysis itself.
    """
    try:
        # Download image
        response = requests.get(image_url, stream=True)
        if not response.ok:
            raise ValueError(
                f"Failed to download image from URL: {response.status_code}")

        # Create temp directory if it doesn't exist
        temp_dir = os.path.join(os.getcwd(), "temp")
        os.makedirs(temp_dir, exist_ok=True)

        # Save image to temp file
        image_path = os.path.join(temp_dir, "temp_design_image.png")
        with open(image_path, "wb") as file:
            file.write(response.content)

        # Run analysis off the event loop
        result = await analyze_design_async(image_path)

        # Clean up temp file
        try:
            os.remove(image_path)
        except Exception as e:
            print(f"Warning: Failed to clean up temp file: {e}")

        return result
    except Exception as e:
        print(f"Error in analyze_design_from_url: {str(e)}")
        return {"error": str(e)}


if __name__ == "__main__":
    result = analyze_design("sample_design.png")
    print(result)


def calculate_local_contrast(region: np.ndarray) -> float:
    """Calculate local contrast ratio for a region of the image."""
    try:
        if region.size == 0:
            return 0.0

        # Convert to grayscale if not already
        if len(region.shape) > 2:
            region = cv2.cvtColor(region, cv2.COLOR_RGB2GRAY)

        # Calculate contrast ratio using WCAG formula
        # (L1 + 0.05) / (L2 + 0.05) where L1 is lighter and L2 is darker
        light = np.max(region) / 255.0
        dark = np.min(region) / 255.0

        return (light + 0.05) / (dark + 0.05)
    except Exception as e:
        print(f"Error in calculate_local_contrast: {str(e)}")
        return 0.0


def calculate_readability_score(font_sizes: List[float], contrast_issues: List[Dict[str, Any]]) -> float:
    """Improved readability score calculation."""
    try:
        if not font_sizes:
            return 0.0

        # Weight factors
        FONT_SIZE_WEIGHT = 0.6
        CONTRAST_WEIGHT = 0.4

        # Calculate font size score (now considers larger fonts more favorably)
        font_size_scores = [min((size / 16.0) ** 0.8, 1.5)
                            for size in font_sizes]
        avg_font_score = sum(font_size_scores) / len(font_size_scores)

        # Calculate contrast score with severity consideration
        if not contrast_issues:
            contrast_score = 1.0
        else:
            severity_weights = {"high": 1.0, "medium": 0.7}
            weighted_issues = sum(severity_weights.get(issue["severity"], 0.5)
                                  for issue in contrast_issues)
            contrast_score = 1.0 - (weighted_issues / len(font_sizes)) * 0.8

        # Combine scores with weights
        final_score = (avg_font_score * FONT_SIZE_WEIGHT +
                       contrast_score * CONTRAST_WEIGHT)

        # Normalize to 0-1 range
        return min(max(final_score, 0.0), 1.0)

    except Exception as e:
        print(f"Error in calculate_readability_score: {str(e)}")
        return 0.0


def detect_content_type(image: np.ndarray, ui_components: List[Dict[str, Any]]) -> str:
    """
    Detect if the image is illustration/art or UI/webpage content.
    Returns: "illustration", "ui", or "mixed"
    """
    try:
        # Check for UI component presence
        ui_confidence = sum(comp["confidence"] for comp in ui_components) / \
            len(ui_components) if ui_components else 0

        # Calculate image complexity using edge detection
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 100, 200)
        edge_density = np.count_nonzero(edges) / edges.size

        # Determine content type based on metrics
        if ui_confidence > 0.7:
            return "ui"
        elif edge_density > 0.1:  # High edge density suggests illustration
            return "illustration"
        else:
            return "mixed"
    except Exception as e:
        print(f"Error in detect_content_type: {str(e)}")
        return "mixed"
