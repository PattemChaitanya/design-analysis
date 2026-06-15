"""Tests for the Playwright-based website scraper.

A fake browser/page stands in for Playwright so the control flow of analyze_url
is exercised without launching real Chromium.
"""
import asyncio

from app.services.website_analyzer import WebsiteAnalyzer


class FakePage:
    def __init__(self):
        self.closed = False
        self.goto_args = None
        self.eval_count = 0

    async def goto(self, url, wait_until=None):
        self.goto_args = (url, wait_until)

    async def content(self):
        return "<html><body>hi</body></html>"

    async def evaluate(self, script):
        self.eval_count += 1
        return f"result-{self.eval_count}"

    async def close(self):
        self.closed = True


class FakeBrowser:
    def __init__(self):
        self.page = FakePage()

    async def new_page(self, viewport=None):
        return self.page


def test_analyze_url_extracts_html_css_js(monkeypatch):
    analyzer = WebsiteAnalyzer()
    fake_browser = FakeBrowser()

    async def fake_init():
        analyzer.browser = fake_browser

    async def fake_close():
        analyzer.browser = None

    monkeypatch.setattr(analyzer, "init_browser", fake_init)
    monkeypatch.setattr(analyzer, "close_browser", fake_close)

    result = asyncio.run(analyzer.analyze_url("https://example.com"))

    # Returns the three expected sections
    assert set(result.keys()) == {"html", "css", "js"}
    assert "<html>" in result["html"]

    # Uses Playwright's API correctly: networkidle wait + two evaluate() calls
    assert fake_browser.page.goto_args == ("https://example.com", "networkidle")
    assert fake_browser.page.eval_count == 2
    assert fake_browser.page.closed is True


def test_save_extracted_content_writes_files(tmp_path):
    analyzer = WebsiteAnalyzer()
    paths = analyzer.save_extracted_content(
        {"html": "<p>x</p>", "css": "body{}", "js": ""}, str(tmp_path))

    # Only non-empty sections are written
    assert set(paths.keys()) == {"html", "css"}
    assert (tmp_path / "extracted.html").read_text() == "<p>x</p>"
