# FastAPI backend image for a Hugging Face Space (Docker SDK).
# Secrets (DATABASE_URL, SECRET_KEY, GEMINI_API_KEY, AWS_*) come from the Space settings, never from this file.
FROM python:3.12-slim

# Tesseract + Mongolian data for OCR of scanned PDFs.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-mon tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Hugging Face runs the container as user 1000.
RUN useradd -m -u 1000 app
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=app:app . .
RUN mkdir -p data/models data/uploads && chown -R app:app /app
USER app

# Download the embedding model during the build, so the first question is not slow.
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', cache_dir='data/models')"

ENV ENVIRONMENT=production STORAGE_BACKEND=s3 PORT=7860
EXPOSE 7860
CMD ["fastapi", "run", "app/main.py", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers"]
