"""
Application settings.

Values are read from environment variables or from the `.env` file in the
backend folder. `.env` holds secrets (API keys) and is never committed to git;
`.env.example` shows which variables exist.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Learning Assistant API"
    environment: str = "development"

    # PostgreSQL (Postgres.app). With no user/password in the URL, psycopg
    # connects as your macOS user, which Postgres.app trusts locally.
    database_url: str = "postgresql+psycopg://localhost:5432/diploma"

    # The Next.js site allowed to call this API from the browser (CORS).
    frontend_origin: str = "http://localhost:3000"
    # More sites allowed to call the API with the login cookie, comma-separated
    # (e.g. the Flutter web app: "http://127.0.0.1:5555,https://app.example.mn").
    extra_origins: str = ""

    # Login. SECRET_KEY signs the login tokens — anyone who knows it could
    # create valid tokens, so it lives only in .env. No default on purpose.
    secret_key: SecretStr = Field(min_length=32)
    access_token_minutes: int = 60 * 24 * 7  # stay logged in for 7 days
    auth_cookie_name: str = "access_token"
    # "lax": the browser sends the login cookie only when the site and the API share a
    #        domain (localhost / 127.0.0.1, or app.example.mn + api.example.mn).
    # "none": also when they are on different domains (e.g. a web app hosted elsewhere).
    #        The cookie is then HTTPS-only (browsers require it) and requests that change
    #        data are accepted only from `allowed_origins` (CSRF protection, see main.py).
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def allowed_origins(self) -> list[str]:
        extra = [o.strip().rstrip("/") for o in self.extra_origins.split(",") if o.strip()]
        return [self.frontend_origin.rstrip("/"), *extra]

    @property
    def auth_cookie_secure(self) -> bool:
        # Browsers drop a SameSite=None cookie that is not Secure.
        return self.is_production or self.auth_cookie_samesite == "none"

    # Course materials. STORAGE_BACKEND=local keeps files on disk (git-ignored `data/`
    # folder); =s3 keeps them in an S3-compatible bucket (Neon Object Storage) so every
    # computer and server sees the same files. Uploads are also staged in upload_dir.
    # The embedding model (~220 MB) is downloaded once into `data/models/`.
    storage_backend: str = "local"  # "local" | "s3"
    s3_bucket: str = "materials"
    # Standard AWS names, filled by `neon env pull` (copy them into backend/.env).
    aws_access_key_id: str | None = None
    aws_secret_access_key: SecretStr | None = None
    aws_endpoint_url_s3: str | None = None
    aws_region: str = "us-east-1"
    upload_dir: Path = _BACKEND_DIR / "data" / "uploads"
    model_cache_dir: Path = _BACKEND_DIR / "data" / "models"
    max_upload_mb: int = 50

    # OCR for scanned PDF pages (Tesseract). Needs the `tesseract` program + "mon" language data;
    # without it, image-only pages simply stay empty (material status no_text).
    ocr_enabled: bool = True
    ocr_languages: str = "mon+eng"
    ocr_dpi: int = 300
    ocr_max_pages: int = 300  # per file — a 300-page scan already takes several minutes
    tesseract_cmd: str | None = None  # full path when `tesseract` is not on PATH
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # LLM (answer router step 5). The provider is pluggable so it can be
    # switched (gemini / ollama / claude …) without code changes.
    llm_provider: str = "gemini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash"
    gemini_fallback_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: int = 45  # then the fallback model is tried
    # M4 drafts: one long JSON answer per material (summary + glossary + quiz).
    draft_timeout_seconds: int = 180
    # Long files are sampled down to about this many characters before asking for drafts
    # (~25k tokens; keeps one request well inside the free tier's per-minute token limit).
    draft_max_chars: int = 80_000
    # Router step 1b: «X гэж юу вэ?» uses an approved glossary term when X means this close.
    glossary_threshold: float = 0.85

    # Answer router thresholds (cosine similarity, 0…1). Measured on F.CSM101 in M2c;
    # see docs/PLAN.md. Tuned further in the evaluation (M7).
    faq_threshold: float = (
        0.75  # FAQ question means the same → teacher's answer (right: 0.79–1.0, wrong: ≤0.56)
    )
    cache_threshold: float = 0.92  # cached question means the same → reuse answer
    # Gate (step 4): the question passes if the best passage is this close in meaning…
    retrieval_strong_threshold: float = 0.50
    # …or at least this close AND one of the question's keywords is in the material.
    retrieval_threshold: float = 0.40
    retrieval_top_k: int = 5  # passages given to the LLM


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them (cached)."""
    return Settings()
