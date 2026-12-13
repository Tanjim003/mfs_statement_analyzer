# Statement Analyzer

**Live app: https://statement-analyzer-g385.onrender.com**

[![CI](https://github.com/Tanjim003/mfs_statement_analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Tanjim003/mfs_statement_analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Upload a **bKash statement PDF** (password-protected is fine) and get back categorized
transactions and a spending analysis: totals, fees, spending by category, top places,
daily and monthly trends. Mobile-first, open source, and built so your statement is
**never stored**.

## Privacy

- The PDF is processed **in memory** and discarded. No database, no file storage, no accounts, no analytics.
- Logs never contain statement contents, passwords or transactions.
- The response is minimized: no transaction IDs, phone numbers or filenames, and person-to-person transfers carry no names.
- **Trust model:** statements are processed on the server. You trust this code (which you can read) and the host it runs on (Render). Self-host it if you'd rather trust only yourself. It's one Docker command (below).

How this is enforced in the code: [ARCHITECTURE.md](ARCHITECTURE.md).

## Stack

| | |
|---|---|
| Backend | Python 3.13, FastAPI, PyMuPDF |
| Frontend | React 19, TypeScript, Vite |
| Deploy | One Docker image (FastAPI serves the React build) on Render, deployed from `main` after CI passes |
| CI | GitHub Actions: backend tests, frontend lint and build, Docker smoke test |

## Run it locally

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt
./dev.sh   # backend + frontend; open the printed "Network" URL on a phone on the same Wi-Fi
```
API docs: http://localhost:8000/docs (disabled in the Docker image).

## Self-host with Docker

```bash
docker build -t statement-analyzer .
docker run --rm -p 8080:8000 --read-only statement-analyzer
# open http://localhost:8080
```
`--read-only` shows the app never writes to disk.

## Tests

```bash
cd backend && ../.venv/bin/python -m pytest
cd frontend && npm run lint && npm run build
```

## Configuration

See [.env.example](.env.example). None of the settings are secret.

## Contributing

Contributions are welcome! Start with [CONTRIBUTING.md](CONTRIBUTING.md). It covers setup,
the privacy rules, and how to report a parsing problem **without sharing your statement**.
Security issues: see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
