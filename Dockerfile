# TinySearch API Docker image
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY src /app/src

RUN pip install --upgrade pip && \
    pip install .[api]

EXPOSE 8000

# Default runtime: expects an index at /data/index
VOLUME ["/data"]

CMD ["python", "-m", "tinysearch.cli", "serve", "--index", "/data/index", "--host", "0.0.0.0", "--port", "8000"]

