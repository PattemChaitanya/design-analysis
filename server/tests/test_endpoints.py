"""End-to-end tests of the HTTP endpoints via FastAPI's TestClient.

The CV/ML analysis is mocked (no models load) and the Figma API is stubbed,
so these tests verify the request -> service -> response *wiring* that the
critical bug fixes were about: tuple unpacking, async/await, response shapes,
status codes and the security guards.
"""
import json

import app.main as main_mod
import app.api.endpoints.design as design_mod


# --- health ---------------------------------------------------------------

def test_health_ok(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# --- image upload analysis ------------------------------------------------

def test_analyze_file_returns_data(client, tiny_png_bytes, monkeypatch):
    async def fake_analyze(path, url_mode=False):
        return {"overall_score": 0.8, "suggestions": []}

    monkeypatch.setattr(main_mod, "analyze_design_async", fake_analyze)

    r = client.post(
        "/api/analyze/file",
        files={"file": ("design.png", tiny_png_bytes, "image/png")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["data"]["overall_score"] == 0.8


def test_upload_size_limit_returns_413(client, monkeypatch):
    # Shrink the cap and confirm the 413 is surfaced (not swallowed into a 500).
    from app.core.config import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE", 10)

    r = client.post(
        "/api/analyze/file",
        files={"file": ("big.png", b"x" * 5000, "image/png")},
    )
    assert r.status_code == 413


# --- Figma analysis (the previously-broken flow) --------------------------

def test_analyze_figma_url_success(client, monkeypatch):
    async def fake_check(file_key, token):
        return True, "https://figma/render.png", {
            "name": "Demo", "lastModified": "2024", "version": "1"}

    async def fake_analyze(image_url, file_key=None, metadata=None):
        return {"overall_score": 0.5, "suggestions": []}

    monkeypatch.setattr(design_mod, "check_figma_access", fake_check)
    monkeypatch.setattr(design_mod, "analyze_design_from_url", fake_analyze)

    r = client.get(
        "/api/design/analyze/url",
        params={"figma_file_key": "KEY"},
        headers={"access-token": "tok"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["data"]["overall_score"] == 0.5
    assert body["figma_metadata"]["name"] == "Demo"


def test_analyze_figma_url_private_returns_403(client, monkeypatch):
    async def fake_check(file_key, token):
        return False, None, None

    monkeypatch.setattr(design_mod, "check_figma_access", fake_check)

    r = client.get("/api/design/analyze/url", params={"figma_file_key": "KEY"})
    assert r.status_code == 403
    assert r.json()["detail"]["requires_token"] is True


def test_analyze_figma_url_no_frames_returns_404(client, monkeypatch):
    async def fake_check(file_key, token):
        return True, None, {"name": "Empty"}

    monkeypatch.setattr(design_mod, "check_figma_access", fake_check)

    r = client.get(
        "/api/design/analyze/url",
        params={"figma_file_key": "KEY"},
        headers={"access-token": "tok"},
    )
    assert r.status_code == 404


def test_analyze_figma_url_rate_limited_returns_429(client, monkeypatch):
    monkeypatch.setattr(design_mod.token_manager,
                        "check_rate_limit", lambda token: False)

    r = client.get(
        "/api/design/analyze/url",
        params={"figma_file_key": "KEY"},
        headers={"access-token": "tok"},
    )
    assert r.status_code == 429


# --- PDF report generation ------------------------------------------------

def test_download_report_with_structured_suggestions(client):
    # A real PDF is built (ReportLab). The structured suggestion object must
    # render without the "expected string" crash the fix addressed.
    analysis = {
        "overall_score": 0.62,
        "dimensions": {"width": 800, "height": 600},
        "layout": {"alignment_score": 0.9, "spacing_score": 0.8,
                   "hierarchy_score": 0.8, "aspect_ratio": 1.33,
                   "follows_rule_of_thirds": True},
        "colors": {
            "dominant_colors": [{"color": [10, 20, 30], "percentage": 0.5}],
            "color_metrics": {"avg_saturation": 100, "avg_brightness": 120,
                              "color_temperature": 1.2, "harmony_score": 0.7},
            "color_scheme": "complementary",
            "distribution": {"balanced": True, "contrast_level": 5.0},
        },
        "accessibility": {"contrast_ratio": 4.6, "color_blindness_friendly": True,
                          "text_readability": {"contrast_issues": []}},
        "suggestions": [{
            "category": "layout", "priority": "high",
            "issue": "Poor alignment", "suggestion": "Improve alignment",
            "specific_actions": ["Use a grid system"],
        }],
        "text_elements": [{"text": "Hi", "confidence": 0.9,
                           "estimated_font_size": 14,
                           "position": {"x1": 0, "y1": 0, "x2": 10, "y2": 10}}],
    }

    r = client.post(
        "/api/design/download-report",
        json={"analysis_data": json.dumps(analysis), "file_name": "r.pdf"},
    )
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content[:4] == b"%PDF"


def test_download_report_requires_input(client):
    r = client.post("/api/design/download-report", json={})
    assert r.status_code == 400


# --- code review SSRF / validation guards ---------------------------------

def test_code_review_requires_files_or_url(client):
    r = client.post("/api/code/review-code", data={})
    assert r.status_code == 400


def test_code_review_blocks_private_ip(client):
    r = client.post("/api/code/review-code", data={"url": "http://10.0.0.1/app"})
    assert r.status_code == 400
    assert "non-public" in r.json()["detail"]


def test_legacy_image_url_blocks_private_ip(client):
    r = client.get("/api/analyze/url", params={"url": "http://10.0.0.1/a.png"})
    assert r.status_code == 400
