# Statement Analyzer: frontend

React 19 + TypeScript + Vite. Mobile-first UI for uploading a statement and viewing
transactions and insights.

```bash
npm install
npm run dev      # http://localhost:5173 ; /api is proxied to the backend on :8000
npm run lint     # oxlint
npm run build    # type-check + production build into dist/
```

In production, FastAPI serves `dist/` from the same origin (see the root
[README](../README.md) and [ARCHITECTURE.md](../ARCHITECTURE.md)). Run `./dev.sh` from the
repo root to start the backend and frontend together.
