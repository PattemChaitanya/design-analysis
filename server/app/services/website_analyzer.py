import os
import asyncio
from pyppeteer import launch
from typing import Dict, Optional, Tuple
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class WebsiteAnalyzer:
    def __init__(self):
        self.browser = None

    async def init_browser(self):
        """Initialize the headless browser"""
        if not self.browser:
            self.browser = await launch(
                headless=True,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )

    async def close_browser(self):
        """Close the browser instance"""
        if self.browser:
            await self.browser.close()
            self.browser = None

    async def analyze_url(self, url: str) -> Dict[str, str]:
        """
        Analyze a website URL and extract HTML and CSS content

        Args:
            url: The website URL to analyze

        Returns:
            Dictionary containing extracted HTML and CSS
        """
        try:
            await self.init_browser()
            page = await self.browser.newPage()

            # Set viewport
            await page.setViewport({'width': 1920, 'height': 1080})

            # Navigate to URL and wait for network idle
            await page.goto(url, {
                'waitUntil': ['networkidle0', 'domcontentloaded', 'load']
            })

            # Extract HTML
            html_content = await page.evaluate('() => document.documentElement.outerHTML')

            # Extract all styles
            styles = await page.evaluate('''
                () => {
                    let styles = '';
                    
                    // Get all stylesheet links
                    const styleSheets = Array.from(document.styleSheets);
                    for (const sheet of styleSheets) {
                        try {
                            const rules = Array.from(sheet.cssRules);
                            for (const rule of rules) {
                                styles += rule.cssText + '\\n';
                            }
                        } catch (e) {
                            // CORS might prevent accessing external stylesheets
                            console.warn('Could not access stylesheet:', e);
                        }
                    }
                    
                    // Get inline styles
                    const elements = document.querySelectorAll('[style]');
                    for (const el of elements) {
                        styles += `/* Inline style for ${el.tagName.toLowerCase()} */\\n`;
                        styles += el.getAttribute('style') + '\\n';
                    }
                    
                    // Get internal styles
                    const styleElements = document.getElementsByTagName('style');
                    for (const style of styleElements) {
                        styles += style.textContent + '\\n';
                    }
                    
                    return styles;
                }
            ''')

            # Extract JavaScript
            js_content = await page.evaluate('''
                () => {
                    let scripts = '';
                    
                    // Get all script tags
                    const scriptElements = document.getElementsByTagName('script');
                    for (const script of scriptElements) {
                        if (!script.src) {
                            scripts += '/* Internal script */\\n';
                            scripts += script.textContent + '\\n';
                        } else {
                            scripts += `/* External script: ${script.src} */\\n`;
                        }
                    }
                    
                    return scripts;
                }
            ''')

            await page.close()

            return {
                'html': html_content,
                'css': styles,
                'js': js_content
            }

        except Exception as e:
            logger.error(f"Error analyzing website: {str(e)}")
            raise
        finally:
            await self.close_browser()

    @staticmethod
    def save_extracted_content(content: Dict[str, str], output_dir: str) -> Dict[str, str]:
        """
        Save extracted content to files

        Args:
            content: Dictionary containing HTML, CSS, and JS content
            output_dir: Directory to save files

        Returns:
            Dictionary with paths to saved files
        """
        os.makedirs(output_dir, exist_ok=True)
        file_paths = {}

        for ext, data in content.items():
            if data:
                filename = f"extracted.{ext}"
                file_path = os.path.join(output_dir, filename)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(data)
                file_paths[ext] = file_path

        return file_paths


# Create a singleton instance
website_analyzer = WebsiteAnalyzer()
