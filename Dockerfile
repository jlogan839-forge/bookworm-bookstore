# Bookworm Bookstore: one image with the Angular frontend and the Flask API.
#
# Build:  docker build -t bookworm .
# Run:    docker run -p 5001:5001 -e ANTHROPIC_API_KEY=sk-ant-... bookworm
# Open:   http://localhost:5001
#
# The Claude API key is NEVER baked into the image. Whoever runs the container
# passes it in at run time (see README "Docker"). Without a key, everything
# works except the AI reading assistant.

# ---- Stage 1: build the Angular app ----
FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python runtime ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FRONTEND_DIST=/app/frontend
WORKDIR /app/backend

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Backend code, including app/data/books.json (the book catalog).
# The SQLite database is created and seeded from books.json on first start.
COPY backend/ ./
COPY --from=frontend /frontend/dist/frontend/browser /app/frontend

# Run as a non-root user that owns the database folder
RUN useradd --create-home bookworm && mkdir -p instance && chown bookworm instance
USER bookworm

EXPOSE 5001
# One worker so the first-start database seeding only runs once
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "1", "--threads", "4", "run:app"]
