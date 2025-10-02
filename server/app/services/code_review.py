import subprocess
import os
from typing import Optional, Dict, List, Any
from app.db.database import SessionLocal, ReviewHistory
from .website_analyzer import website_analyzer
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)


def validate_file_requirements(js_file: Optional[str], css_file: Optional[str], html_file: Optional[str]) -> Dict[str, Any]:
    """
    Validate that all required files are provided

    Returns:
        Dictionary containing validation result and any missing files
    """
    missing_files = []
    if not html_file:
        missing_files.append("HTML")
    if not css_file:
        missing_files.append("CSS")
    if not js_file:
        missing_files.append("JavaScript")

    return {
        "is_valid": len(missing_files) == 0,
        "missing_files": missing_files
    }


def run_eslint(js_file_path):
    """Runs ESLint on the given JavaScript file and returns issues."""
    try:
        result = subprocess.run(
            ["npx", "eslint", js_file_path, "--format", "json"], capture_output=True, text=True)
        return result.stdout
    except Exception as e:
        logger.error(f"Error running eslint: {str(e)}")
        return str(e)


def run_stylelint(css_file_path):
    """Runs Stylelint on the given CSS file and returns issues."""
    try:
        result = subprocess.run(["npx", "stylelint", css_file_path,
                                "--formatter", "json"], capture_output=True, text=True)
        return result.stdout
    except Exception as e:
        logger.error(f"Error running stylelint: {str(e)}")
        return str(e)


def run_htmlhint(html_file_path):
    """Runs HTMLHint on the given HTML file and returns issues."""
    try:
        result = subprocess.run(
            ["npx", "htmlhint", html_file_path, "--format", "json"], capture_output=True, text=True)
        return result.stdout
    except Exception as e:
        logger.error(f"Error running htmlhint: {str(e)}")
        return str(e)


def run_lighthouse(url):
    """Runs Lighthouse audit for performance and accessibility."""
    try:
        result = subprocess.run(["npx", "lighthouse", url, "--quiet", "--output",
                                "json", "--chrome-flags=--headless"], capture_output=True, text=True)
        return result.stdout
    except Exception as e:
        return str(e)


async def analyze_code(js_path: Optional[str], css_path: Optional[str], html_path: Optional[str], url: Optional[str] = None) -> Dict[str, Any]:
    """Analyze code files or website URL."""
    try:
        results = {
            "issues": [],
            "suggestions": [],
            "best_practices": [],
            "validation": None
        }

        if url:
            # Extract content from URL using Puppeteer
            extracted_content = await website_analyzer.analyze_url(url)

            # Save extracted content to files
            temp_dir = settings.TEMP_FOLDER
            file_paths = website_analyzer.save_extracted_content(
                extracted_content, temp_dir)

            # Update paths for analysis
            js_path = file_paths.get('js')
            css_path = file_paths.get('css')
            html_path = file_paths.get('html')
        else:
            # Validate uploaded files
            validation = validate_file_requirements(
                js_path, css_path, html_path)
            results["validation"] = validation

            if not validation["is_valid"]:
                results["suggestions"].append(
                    f"Please provide all required files for accurate analysis. Missing: {', '.join(validation['missing_files'])}"
                )

        # Analyze JavaScript if available
        if js_path:
            js_results = run_eslint(js_path)
            results["issues"].extend(parse_eslint_results(js_results))

        # Analyze CSS if available
        if css_path:
            css_results = run_stylelint(css_path)
            results["issues"].extend(parse_stylelint_results(css_results))

        # Analyze HTML if available
        if html_path:
            html_results = run_htmlhint(html_path)
            results["issues"].extend(parse_htmlhint_results(html_results))

        return results

    except Exception as e:
        logger.error(f"Error in analyze_code: {str(e)}")
        return {
            "error": str(e),
            "issues": [],
            "suggestions": [],
            "best_practices": []
        }


def parse_eslint_results(results: str) -> List[str]:
    """Parse ESLint results into a list of issues"""
    try:
        import json
        data = json.loads(results)
        issues = []
        for result in data:
            for message in result.get("messages", []):
                issues.append(
                    f"JavaScript: {message.get('message')} at line {message.get('line')}")
        return issues
    except Exception as e:
        logger.error(f"Error parsing ESLint results: {str(e)}")
        return [f"Error parsing JavaScript analysis: {str(e)}"]


def parse_stylelint_results(results: str) -> List[str]:
    """Parse Stylelint results into a list of issues"""
    try:
        import json
        data = json.loads(results)
        issues = []
        for result in data:
            for warning in result.get("warnings", []):
                issues.append(
                    f"CSS: {warning.get('text')} at line {warning.get('line')}")
        return issues
    except Exception as e:
        logger.error(f"Error parsing Stylelint results: {str(e)}")
        return [f"Error parsing CSS analysis: {str(e)}"]


def parse_htmlhint_results(results: str) -> List[str]:
    """Parse HTMLHint results into a list of issues"""
    try:
        import json
        data = json.loads(results)
        issues = []
        for result in data:
            issues.append(
                f"HTML: {result.get('message')} at line {result.get('line')}")
        return issues
    except Exception as e:
        logger.error(f"Error parsing HTMLHint results: {str(e)}")
        return [f"Error parsing HTML analysis: {str(e)}"]


def analyze_javascript(file_path: str):
    """Analyze JavaScript code."""
    return {
        "issues": ["Placeholder JavaScript issue"],
        "suggestions": ["Placeholder JavaScript suggestion"],
        "best_practices": ["Placeholder JavaScript best practice"]
    }


def analyze_css(file_path: str):
    """Analyze CSS code."""
    return {
        "issues": ["Placeholder CSS issue"],
        "suggestions": ["Placeholder CSS suggestion"],
        "best_practices": ["Placeholder CSS best practice"]
    }


def analyze_html(file_path: str):
    """Analyze HTML code."""
    return {
        "issues": ["Placeholder HTML issue"],
        "suggestions": ["Placeholder HTML suggestion"],
        "best_practices": ["Placeholder HTML best practice"]
    }


def analyze_url(url: str):
    """Analyze website URL."""
    return {
        "issues": ["Placeholder URL issue"],
        "suggestions": ["Placeholder URL suggestion"],
        "best_practices": ["Placeholder URL best practice"]
    }
