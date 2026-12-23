# Architecture

How Statement Analyzer is put together, and why. Read this before proposing a large change.

## The core rule: privacy first

A statement is uploaded, analysed in memory, and the result is sent back. **Nothing is
stored**: no database, no file storage, no accounts, no analytics. Logs never contain PDF
contents, passwords, transactions or exception messages (only exception type names).

**Trust model:** users trust this code *and* the host. Statements are processed on the
server (Render), which as the host could technically see data in memory. Parsing in the
browser (so the statement never leaves the device) is a possible future direction.

## Request flow

```
Browser ──HTTPS──► Render ──► uvicorn ──► FastAPI
                                           ├─ GET  /                 React app (static files)
                                           ├─ GET  /health           health check
                                           └─ POST /api/v1/statements/analyze
                                                 1. BodySizeLimitMiddleware (≤ 5 MB, streamed count)
                                                 2. read upload in RAM, check %PDF- header
                                                 3. worker thread: decrypt + extract text (PyMuPDF)
                                                 4. parse table → transactions → categorize
                                                 5. sanitize descriptions → summary/insights
                                                 6. JSON response (Cache-Control: no-store)
```

## Code map

| Path | What it does |
|---|---|
| `backend/app/main.py` | App factory: middleware, routes, optional static frontend |
| `backend/app/config.py` | Limits and environment settings |
| `backend/app/middleware/body_size_limit.py` | Rejects oversized requests before parsing |
| `backend/app/api/statements.py` | The analyze endpoint and its error handling |
| `backend/app/parser/pdf_parser.py` | Opens (and decrypts) the PDF in memory |
| `backend/app/parser/table_parser.py` | Reads the transaction table **by position** |
| `backend/app/parser/transaction_parser.py` | Line-based fallback parser |
| `backend/app/services/categorizations_service.py` | Rule-based categories |
| `backend/app/services/sanitizer.py` | Removes phone numbers, emails, IDs from descriptions |
| `backend/app/services/insights.py` | Totals, categories, trends |
| `backend/app/services/ml_classifier.py` | Experimental ML classifier, **not used by the API** |
| `backend/tests/pdf_factory.py` | Generates synthetic statement PDFs for tests |
| `frontend/src/` | React UI (Home, Upload, Activity, Insights) |

## Key decisions

**One service, one origin.** FastAPI serves both the API and the built React app. No CORS
in production, one URL, HTTPS from the host. Locally, Vite serves the UI and proxies `/api`.

**Uploads never touch disk.** Starlette normally spools uploads over 1 MB to a temp file;
the spool threshold is raised to the request limit, and the size limit is enforced in ASGI
middleware (Content-Length *and* a streamed byte count). CI runs the image with a read-only
filesystem to prove it.

**Minimized response.** The API returns only date, time, type, a sanitized description,
category, signed amount, fee and balance. No filename, no transaction ID. Person-to-person
transfers get an empty description, because a regex can't tell a person's name from a shop's.

**Parse by position.** The bKash app's PDFs store text in an order unrelated to the visual
layout, so the table parser assigns text to columns and rows by coordinates, anchored on the
header labels. The line-based parser is a fallback for PDFs without a recognizable header.

**CPU work off the event loop.** PDF parsing runs in a worker thread, so one upload doesn't
block other requests.

**Rules before ML.** Categories come from transaction-type rules, then keywords. The ML
classifier is an experiment and isn't wired in (its labels don't match the rules' labels yet).

**Docker.** A two-stage image: Node builds the frontend, then a slim Python image runs it as
a non-root user. Render builds it from the `Dockerfile` and deploys `main` only after CI passes.

## Known limitations

- Only bKash statements are supported, and only some transaction types are mapped.
- Categories come from a hand-kept list of businesses and words, so unknown or unusually
  spelled names end up in "Other".
- Dates are returned as the statement's strings (`05-May-24`), not normalized.
- The free host sleeps when idle, so the first request can take up to a minute.
