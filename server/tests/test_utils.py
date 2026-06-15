"""Unit tests for URL validation, filename sanitisation and the SSRF guard."""
import app.core.utils as utils
from app.core.utils import (
    validate_url,
    validate_image_url,
    sanitize_filename,
    is_safe_public_url,
)


def test_validate_url_accepts_normal_websites():
    # Generic validator must accept ordinary site URLs (used by code review).
    assert validate_url("https://example.com")
    assert validate_url("http://example.com/some/path")


def test_validate_url_rejects_bad_input():
    assert not validate_url("ftp://example.com")
    assert not validate_url("not-a-url")
    assert not validate_url("https://")


def test_validate_image_url_accepts_images_and_figma():
    assert validate_image_url("https://cdn.example.com/banner.png")
    assert validate_image_url("https://www.figma.com/file/abc123/Design")


def test_validate_image_url_rejects_plain_pages():
    # A normal page is neither an image nor a Figma URL.
    assert not validate_image_url("https://example.com/about")


def test_sanitize_filename_strips_path_traversal():
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert "/" not in sanitize_filename("a/b/c.png")
    assert "\\" not in sanitize_filename("a\\b\\c.png")


def test_ssrf_guard_blocks_loopback():
    # localhost always resolves to a loopback address.
    assert not is_safe_public_url("http://localhost:5000")


def test_ssrf_guard_blocks_private_literal_ip():
    assert not is_safe_public_url("http://10.0.0.1/internal")
    assert not is_safe_public_url("http://169.254.169.254/latest/meta-data")


def test_ssrf_guard_rejects_non_http_scheme():
    assert not is_safe_public_url("file:///etc/passwd")


def test_ssrf_guard_allows_public_host(monkeypatch):
    def fake_getaddrinfo(host, *args, **kwargs):
        return [(2, 1, 6, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(utils.socket, "getaddrinfo", fake_getaddrinfo)
    assert is_safe_public_url("https://example.com")
