"""
Services module for Design Analysis Service
"""

# This file is intentionally empty to make the directory a Python package

# Import core functions for easy access
from .ai import analyze_design, analyze_design_async, analyze_design_from_url
from .file_service import save_uploaded_file, process_multiple_files
from .token_service import token_manager
from .figma import fetch_figma_data, fetch_figma_screenshots, extract_file_key_from_url, check_figma_access
from .report_generator import generate_pdf_report
from .code_review import analyze_code

__all__ = [
    'analyze_design',
    'analyze_design_async',
    'analyze_design_from_url',
    'save_uploaded_file',
    'process_multiple_files',
    'token_manager',
    'fetch_figma_data',
    'fetch_figma_screenshots',
    'extract_file_key_from_url',
    'check_figma_access',
    'generate_pdf_report',
    'analyze_code'
]
