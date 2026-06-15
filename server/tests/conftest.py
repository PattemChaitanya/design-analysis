"""Shared pytest fixtures and path setup for the server test suite."""
import io
import os
import sys

import pytest

# Make the `app` package importable regardless of where pytest is invoked from.
SERVER_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    """A FastAPI TestClient bound to the real application."""
    return TestClient(app)


@pytest.fixture
def tiny_png_bytes():
    """Bytes of a real (tiny) PNG so file-upload validation passes."""
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (123, 200, 50)).save(buf, format="PNG")
    return buf.getvalue()
