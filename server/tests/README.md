# Server tests

Fast, dependency-light test suite for the FastAPI server. The heavy CV/ML
inference (YOLO, EasyOCR) and the Figma REST API are mocked, so the tests run in
under a second and **do not require Torch, Ultralytics, EasyOCR or a GPU**.

## Run

```bash
cd server
pip install -r requirements-test.txt
python -m pytest tests/ -v
```

## What is covered

| File                    | Focus                                                                 |
| ----------------------- | --------------------------------------------------------------------- |
| `test_utils.py`         | URL validation (generic vs image), filename sanitisation, SSRF guard  |
| `test_figma.py`         | File-key extraction (`/file/` and `/design/`), `check_figma_access` 3-tuple + image resolution (httpx stubbed) |
| `test_ai_logic.py`      | Overall-score weighting, numpy→native conversion, structured suggestion generation |
| `test_token_service.py` | Per-token rate limiting                                                |
| `test_endpoints.py`     | Live request→response flow via `TestClient`: image upload, Figma analyse (200/403/404/429), PDF report, code-review guards, upload size limit |

These tests assert the request → service → response **wiring** — exactly the
class of bugs that were fixed (tuple unpacking, async/await, response shapes,
status codes, security guards). They intentionally do not validate pixel-level
CV accuracy, which requires the full model stack.

> Note: the suite pins `httpx<0.28` because the bundled `starlette` `TestClient`
> still uses the removed `app=` shortcut. The application code itself works with
> newer httpx.
