# Contributing

Thanks for helping! Bug reports, new statement formats, categorization rules, UI fixes and
tests are all welcome. Read [ARCHITECTURE.md](ARCHITECTURE.md) first: it explains the
privacy rules every change has to respect.

## The privacy rules (non-negotiable)

1. **Never commit, attach or paste a real statement**, a screenshot of one, real transaction
   details, phone numbers or passwords: not in code, tests, issues, PRs or commit messages.
   `*.pdf` is gitignored for this reason.
2. **Test data is synthetic.** Generate PDFs with `backend/tests/pdf_factory.py`.
3. **Don't log, store, cache or send user data anywhere.** No new database, file writes,
   analytics or third-party calls without discussing it in an issue first.

### Reporting a parsing problem without sharing your statement

```bash
cd backend
../.venv/bin/python -m scripts.inspect_layout path/to/your-statement.pdf
```
It asks for the password interactively and prints the statement's *shape*, with every digit
replaced by `9` and every letter by `a`/`A`. Paste that output into the issue.

## Development setup

Requirements: Python 3.13, Node 24, (optional) Docker.

```bash
git clone https://github.com/Tanjim003/mfs_statement_analyzer.git
cd mfs_statement_analyzer
python3.13 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
./dev.sh            # backend on :8000 + frontend on :5173 (installs npm packages on first run)
```
API docs: http://localhost:8000/docs.

## Before you open a pull request

```bash
cd backend && ../.venv/bin/python -m pytest      # backend tests
cd frontend && npm run lint && npm run build      # lint + type-check + build
docker build -t statement-analyzer . && docker run --rm --read-only -p 8080:8000 statement-analyzer   # optional
```
CI runs the same checks on every pull request. A PR can only be merged when they pass.

## Workflow

1. For anything bigger than a small fix, open an issue first so we can agree on the approach.
2. Fork the repo and create a branch: `fix/short-description` or `feat/short-description`.
3. Keep PRs small and focused, and add tests for new behaviour.
4. Write commit messages in the imperative: "Handle Add Money transactions", not "handled…".
5. Open the PR and fill in the template. `main` is protected: every change goes through a PR
   with passing CI. Every PR is reviewed by the maintainer ([@Tanjim003](https://github.com/Tanjim003)),
   who also does the final merge, so please be patient. Small PRs get reviewed faster.

## Good first contributions

- Map more bKash transaction types (Add Money, Pay Bill, Bank Transfer…) with synthetic tests
- Add a missing business to `KNOWN_BUSINESSES` in `backend/app/services/categorizations_service.py`
- Normalize dates to ISO format
- Frontend tests

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).
