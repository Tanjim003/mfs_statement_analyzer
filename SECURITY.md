# Security Policy

Statement Analyzer handles people's financial statements, so security and privacy
reports are taken seriously.

## Reporting a vulnerability

**Please don't open a public issue.** Report privately through
[GitHub private vulnerability reporting](https://github.com/Tanjim003/mfs_statement_analyzer/security/advisories/new).

Include what you found, how to reproduce it, and the impact you expect. Don't include
real statements or anyone's personal data. A synthetic PDF or the masked output of
`backend/scripts/inspect_layout.py` is enough.

You can expect an acknowledgement within 7 days. This is a small volunteer project,
so fixes may take longer; you'll be kept informed and credited unless you'd rather not be.

## Scope

Especially interesting:
- Any way statement contents, passwords or transactions could be **logged, stored, cached
  or written to disk**, or leak into responses or error messages
- Bypassing the upload size limit or crashing the service with a crafted PDF
- Cross-site issues in the web UI

Out of scope: denial of service by sheer request volume against the free-tier demo, and
findings in third-party platforms (Render, GitHub) themselves.

## Supported versions

Only the latest version on `main` (which is what the hosted instance runs).
