"""Where uploaded course files live: local disk or an S3 bucket (Neon Object Storage).

The rest of the app only uses `get_storage()`:
- `put(key, path)`        store a finished upload (the temp file is moved / uploaded)
- `local_copy(key)`       a file on disk to parse (S3: downloaded to a temp file, removed after)
- `response(key, …)`      send the file to the browser (permission is checked by the caller)
- `delete(key)` / `exists(key)`

The key is `Material.stored_name` (random hex + extension), so nothing in the database
changes when switching backends. The bucket is private: the browser never talks to it,
the API streams the file after its own permission check.
"""

import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from botocore.exceptions import ClientError
from fastapi.responses import FileResponse, Response, StreamingResponse

from app.core.config import get_settings

_CHUNK = 1024 * 1024


def content_disposition(filename: str, inline: bool) -> str:
    """Same header Starlette's FileResponse builds (UTF-8 names such as Mongolian ones)."""
    kind = "inline" if inline else "attachment"
    quoted = quote(filename)
    if quoted != filename:
        return f"{kind}; filename*=utf-8''{quoted}"
    return f'{kind}; filename="{filename}"'


class LocalStorage:
    def __init__(self, directory: Path):
        self.dir = directory

    def _path(self, key: str) -> Path:
        return self.dir / key

    def put(self, key: str, src: Path, content_type: str) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        if src != self._path(key):
            shutil.move(src, self._path(key))

    @contextmanager
    def local_copy(self, key: str) -> Iterator[Path]:
        path = self._path(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        yield path

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def response(self, key: str, media_type: str, filename: str, inline: bool) -> Response:
        if not self.exists(key):
            raise FileNotFoundError(key)
        return FileResponse(
            self._path(key),
            media_type=media_type,
            filename=filename,
            content_disposition_type="inline" if inline else "attachment",
        )

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class S3Storage:
    def __init__(self, client, bucket: str):
        self.s3 = client
        self.bucket = bucket

    def put(self, key: str, src: Path, content_type: str) -> None:
        self.s3.upload_file(str(src), self.bucket, key, ExtraArgs={"ContentType": content_type})
        src.unlink(missing_ok=True)

    @contextmanager
    def local_copy(self, key: str) -> Iterator[Path]:
        suffix = Path(key).suffix
        with tempfile.TemporaryDirectory(prefix="material-") as tmp:
            path = Path(tmp) / f"file{suffix}"
            try:
                self.s3.download_file(self.bucket, key, str(path))
            except ClientError as exc:
                raise _not_found(exc, key) from exc
            yield path

    def exists(self, key: str) -> bool:
        try:
            self.s3.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as exc:
            if isinstance(_not_found(exc, key), FileNotFoundError):
                return False
            raise

    def response(self, key: str, media_type: str, filename: str, inline: bool) -> Response:
        try:
            obj = self.s3.get_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            raise _not_found(exc, key) from exc
        return StreamingResponse(
            obj["Body"].iter_chunks(_CHUNK),
            media_type=media_type,
            headers={
                "Content-Length": str(obj["ContentLength"]),
                "Content-Disposition": content_disposition(filename, inline),
            },
        )

    def delete(self, key: str) -> None:
        self.s3.delete_object(Bucket=self.bucket, Key=key)  # no error if it is already gone


def _not_found(exc: ClientError, key: str) -> Exception:
    """A missing object becomes FileNotFoundError; any other S3 error stays as it is."""
    code = str(exc.response.get("Error", {}).get("Code", ""))
    return FileNotFoundError(key) if code in {"404", "NoSuchKey", "NotFound"} else exc


def s3_client():
    import boto3
    from botocore.config import Config

    s = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=s.aws_endpoint_url_s3,
        region_name=s.aws_region,
        aws_access_key_id=s.aws_access_key_id,
        aws_secret_access_key=(
            s.aws_secret_access_key.get_secret_value() if s.aws_secret_access_key else None
        ),
        # Neon needs path-style addresses (endpoint/bucket/key) and SigV4.
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


@lru_cache
def get_storage() -> LocalStorage | S3Storage:
    s = get_settings()
    if s.storage_backend == "s3":
        return S3Storage(s3_client(), s.s3_bucket)
    if s.storage_backend != "local":
        raise ValueError(f"unknown STORAGE_BACKEND: {s.storage_backend}")
    return LocalStorage(s.upload_dir)
