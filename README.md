# Design Analysis

An AI-powered design review tool. Submit a UI/UX design and get back automated
quality metrics — detected components, text/OCR, layout scores, colour analysis,
accessibility (WCAG contrast + colour-blindness simulation), an overall score and
improvement suggestions — plus a downloadable PDF report.

Three input modes:

1. **Upload an image** of a design (PNG/JPG).
2. **Figma link + Personal Access Token** — the server renders the file's frames
   via the Figma API and analyses the first frame.
3. **Website files (HTML/CSS/JS) or a URL** — runs linters (ESLint / Stylelint /
   HTMLHint) over the code.

## Architecture

```
client/   React 19 SPA (Create React App, MUI, Context API)  ->  http://localhost:3000
server/   FastAPI + uvicorn                                       http://localhost:5000
          ├─ app/api/endpoints   design + code routers
          ├─ app/services        ai (YOLOv8 / EasyOCR / OpenCV), figma,
          │                      code_review, website_analyzer, report_generator,
          │                      file_service, token_service
          ├─ app/core            config, utils
          └─ app/db              SQLAlchemy + SQLite
```

The client talks to the server over HTTP. The server runs the computer-vision
pipeline and (for Figma) calls the Figma REST API. Heavy CV/ML work runs in a
single-worker thread pool so it does not block the async event loop.

## Running the server

```bash
cd server
python -m venv venv
venv\Scripts\activate            # Windows  (source venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
```

Interactive API docs: http://localhost:5000/docs

Notes:
- The YOLO weights (`yolov8n.pt`) are **not** committed; `ultralytics` downloads
  them automatically on first run (requires internet once).
- The SQLite database is created automatically on first run.
- Copy `server/.env.example` to `server/.env` if you want to set defaults.

## Running the client

```bash
cd client
npm install
npm start
```

By default the client calls `http://localhost:5000/api`. Override with
`REACT_APP_API_BASE_URL` if the server runs elsewhere.

## Tests

A fast server test suite lives in `server/tests/`. It mocks the CV/ML inference
and the Figma API, so it runs in under a second without Torch or a GPU:

```bash
cd server
pip install -r requirements-test.txt
python -m pytest tests/ -v
```

See [server/tests/README.md](server/tests/README.md) for coverage details.

## Key API endpoints

| Method | Path                              | Purpose                                   |
| ------ | --------------------------------- | ----------------------------------------- |
| POST   | `/api/analyze/file`               | Analyse an uploaded design image          |
| GET    | `/api/design/analyze/url`         | Analyse a Figma file (token via header)   |
| POST   | `/api/code/review-code`           | Lint uploaded HTML/CSS/JS or a URL        |
| POST   | `/api/design/download-report`     | Generate a PDF report from analysis data  |

The Figma Personal Access Token is sent in the `access-token` request header and
is never logged or persisted.

## Known limitations

- UI-component detection uses a COCO-pretrained YOLOv8 model, so detected
  "components" are general objects rather than UI primitives. Treat the
  component layer as approximate.
- Code review by URL/files requires the relevant Node linters to be available on
  the host (`npx eslint`, `stylelint`, `htmlhint`).
- There is no authentication layer; run behind your own access control if
  exposed beyond localhost.

## License

MIT — see [LICENSE](LICENSE).
