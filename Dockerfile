# syntax=docker/dockerfile:1
# One image with the API and the built React app. Why: see ARCHITECTURE.md.

# ---------- Stage 1: build the React app (needs Node) ----------
FROM node:24-slim AS frontend
WORKDIR /frontend
# Dependency manifests first, so `npm ci` stays cached until they change.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# PostHog settings. Vite bakes VITE_* values into the JavaScript at build time,
# and .dockerignore keeps .env out of the image, so they come in as build args.
# Render passes the service's environment variables as build args. Without
# them the build still works and analytics is simply off (see src/posthog.ts).
# The phc_ project token is public by design: it ships in the browser bundle.
ARG VITE_PUBLIC_POSTHOG_PROJECT_TOKEN=""
ARG VITE_PUBLIC_POSTHOG_HOST=""
RUN npm run build

# ---------- Stage 2: the runtime (needs only Python) ----------
FROM python:3.13-slim AS runtime
# No .pyc files (lets the app run on a read-only filesystem) and unbuffered
# logs. STATIC_DIR makes FastAPI serve the React build; API docs are off.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STATIC_DIR=/app/static \
    API_DOCS_ENABLED=false
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=frontend /frontend/dist ./static
# Least privilege: the PDF parser handles untrusted input, so don't run as root.
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
# Render sets $PORT. A shell is needed to expand it; `exec` replaces the shell
# so uvicorn is PID 1 and receives SIGTERM for a graceful shutdown.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
