"""Tests for Figma file-key parsing and the check_figma_access flow.

The Figma REST API is stubbed with a fake httpx.AsyncClient so no network
calls are made. These tests cover the bug that previously made the Figma
endpoint always 500: check_figma_access now returns a 3-tuple and resolves the
rendered image URL.
"""
import asyncio

import httpx
import pytest

import app.services.figma as figma
from app.services.figma import extract_file_key_from_url


# --- file key extraction --------------------------------------------------

def test_extract_file_key_from_legacy_file_url():
    assert extract_file_key_from_url(
        "https://www.figma.com/file/ABC123/My-Design") == "ABC123"


def test_extract_file_key_from_modern_design_url():
    assert extract_file_key_from_url(
        "https://www.figma.com/design/XYZ789/Thing?node-id=1-2") == "XYZ789"


def test_extract_file_key_passthrough_for_raw_key():
    assert extract_file_key_from_url("RAWKEY123") == "RAWKEY123"


# --- fake httpx client ----------------------------------------------------

class FakeResponse:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json = json_data or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request(
                "GET", "https://api.figma.com/v1/files/KEY")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError(
                "error", request=request, response=response)

    def json(self):
        return self._json


class FakeAsyncClient:
    def __init__(self, responses):
        self._responses = list(responses)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, **kwargs):
        return self._responses.pop(0)


def _patch_client(monkeypatch, responses):
    monkeypatch.setattr(
        figma.httpx, "AsyncClient", lambda *a, **k: FakeAsyncClient(responses))


# --- check_figma_access ---------------------------------------------------

def test_check_access_resolves_first_frame_image(monkeypatch):
    file_resp = FakeResponse(200, {
        "name": "My Design",
        "lastModified": "2024-01-01",
        "version": "7",
        "document": {"children": [
            {"type": "FRAME", "id": "1:2", "children": []},
        ]},
    })
    img_resp = FakeResponse(
        200, {"images": {"1:2": "https://figma-bucket/render.png"}})
    _patch_client(monkeypatch, [file_resp, img_resp])

    ok, image_url, metadata = asyncio.run(
        figma.check_figma_access("KEY", "token"))

    assert ok is True
    assert image_url == "https://figma-bucket/render.png"
    assert metadata["name"] == "My Design"
    assert metadata["version"] == "7"


def test_check_access_private_file_returns_false(monkeypatch):
    _patch_client(monkeypatch, [FakeResponse(403)])

    ok, image_url, metadata = asyncio.run(
        figma.check_figma_access("KEY", None))

    assert ok is False
    assert image_url is None
    assert metadata is None


def test_check_access_accessible_but_no_frames(monkeypatch):
    file_resp = FakeResponse(200, {
        "name": "Empty",
        "document": {"children": []},
    })
    _patch_client(monkeypatch, [file_resp])

    ok, image_url, metadata = asyncio.run(
        figma.check_figma_access("KEY", "token"))

    assert ok is True
    assert image_url is None
    assert metadata["name"] == "Empty"
