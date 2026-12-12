#BUILD FRONTEND (VUE 3 + TAILWINDCSS)
FROM oven/bun:1-alpine AS frontend-builder
WORKDIR /frontend
COPY frontend/package.json frontend/bun.lock ./
RUN bun install --frozen-lockfile
COPY frontend/ ./
RUN bun run build

# RUNTIME BACKEND (Python + uv + FastAPI)
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# INSTALL DEPENDENCIES TO USE DOCKER LAYER CACHING
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# COPY BACKEND SOURCE CODE & STATIC BUILD FRONTEND
COPY backend/app ./app
COPY --from=frontend-builder /frontend/dist ./frontend_dist

ENV SFM_ROOT_DIR=/data
ENV SFM_DB_PATH=/app/db/sfm.db
ENV SFM_FRONTEND_DIST=/app/frontend_dist

EXPOSE 8000
CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

