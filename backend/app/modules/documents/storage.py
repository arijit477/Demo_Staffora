"""Private object-storage abstraction and file-signature validation.

Designed to swap LocalPrivateStorage for AWS S3 pre-signed/streaming storage
in production without changing service or router contracts.
"""

import hashlib
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

from app.core.exceptions import NotFoundError, ValidationError

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

_ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def validate_uploaded_file(
    *,
    filename: str,
    content: bytes,
    claimed_mime: str | None = None,
) -> tuple[str, str, str]:
    """Validate file size, extension, and magic-byte signature.

    Returns (safe_filename, verified_mime_type, sha256_hex).
    Never trusts browser-supplied MIME types alone.
    """
    if not content:
        raise ValidationError("Uploaded file cannot be empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValidationError("Uploaded file exceeds the 10 MB maximum size limit.")

    safe_name = Path(filename).name.strip()
    if not safe_name:
        raise ValidationError("Invalid filename.")

    ext = Path(safe_name).suffix.lower()
    if ext not in _ALLOWED_EXTENSIONS:
        allowed_exts = ", ".join(sorted(_ALLOWED_EXTENSIONS))
        raise ValidationError(f"Unsupported file extension '{ext}'. Allowed: {allowed_exts}.")

    expected_mime = _ALLOWED_EXTENSIONS[ext]

    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise ValidationError("File content does not match a valid PDF signature.")
    elif ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValidationError("File content does not match a valid PNG signature.")
    elif ext in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise ValidationError("File content does not match a valid JPEG signature.")
    elif ext == ".docx" and not content.startswith(b"PK\x03\x04"):
        raise ValidationError("File content does not match a valid DOCX archive signature.")
    elif ext == ".txt":
        if b"\x00" in content:
            raise ValidationError("Text file contains invalid binary null bytes.")
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValidationError("Text file must be valid UTF-8.") from exc

    if (
        claimed_mime
        and claimed_mime != "application/octet-stream"
        and claimed_mime != expected_mime
    ):
        if not (ext in {".jpg", ".jpeg"} and claimed_mime == "image/jpg"):
            raise ValidationError("Uploaded file MIME type does not match its content signature.")

    sha256_hex = hashlib.sha256(content).hexdigest()
    return safe_name, expected_mime, sha256_hex


class StorageBackend(Protocol):
    """Abstract private storage backend interface (S3-compatible)."""

    def put_object(self, key: str, content: bytes, *, content_type: str | None = None) -> None: ...

    def get_object(self, key: str) -> bytes: ...

    def delete_object(self, key: str) -> None: ...

    def object_exists(self, key: str) -> bool: ...

    def generate_presigned_download_url(
        self, key: str, *, expires_in: int = 120, filename: str | None = None
    ) -> str | None: ...


class LocalPrivateStorage:
    """Private filesystem storage for development and automated tests."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = (base_dir or Path(__file__).resolve().parents[3] / "storage").resolve()
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, key: str) -> Path:
        target = (self._base_dir / key).resolve()
        if not str(target).startswith(str(self._base_dir)):
            raise ValidationError("Invalid storage key path.")
        return target

    def put_object(self, key: str, content: bytes, *, content_type: str | None = None) -> None:
        path = self._resolve_safe_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def get_object(self, key: str) -> bytes:
        path = self._resolve_safe_path(key)
        if not path.is_file():
            raise NotFoundError("Document binary could not be located in storage.")
        return path.read_bytes()

    def delete_object(self, key: str) -> None:
        path = self._resolve_safe_path(key)
        if path.is_file():
            path.unlink()

    def object_exists(self, key: str) -> bool:
        return self._resolve_safe_path(key).is_file()

    def generate_presigned_download_url(
        self, key: str, *, expires_in: int = 120, filename: str | None = None
    ) -> str | None:
        return None


class S3PrivateStorage:
    """AWS S3 private object storage adapter (Block Public Access + AES256 + presigned URLs)."""

    def __init__(
        self,
        *,
        bucket_name: str,
        region: str = "eu-west-2",
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        client: object | None = None,
    ) -> None:
        import boto3
        from botocore.config import Config

        self.bucket_name = bucket_name
        if client is not None:
            self._client = client
        else:
            kwargs: dict[str, object] = {
                "region_name": region,
                "config": Config(signature_version="s3v4", retries={"max_attempts": 3}),
            }
            if endpoint_url:
                kwargs["endpoint_url"] = endpoint_url
            if access_key_id and secret_access_key:
                kwargs["aws_access_key_id"] = access_key_id
                kwargs["aws_secret_access_key"] = secret_access_key
            self._client = boto3.client("s3", **kwargs)  # type: ignore[call-overload]

    def put_object(self, key: str, content: bytes, *, content_type: str | None = None) -> None:
        extra: dict[str, object] = {"ServerSideEncryption": "AES256"}
        if content_type:
            extra["ContentType"] = content_type
        self._client.put_object(Bucket=self.bucket_name, Key=key, Body=content, **extra)  # type: ignore[attr-defined]

    def get_object(self, key: str) -> bytes:
        from botocore.exceptions import ClientError

        try:
            resp = self._client.get_object(Bucket=self.bucket_name, Key=key)  # type: ignore[attr-defined]
            return bytes(resp["Body"].read())
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"NoSuchKey", "404"}:
                raise NotFoundError("Document binary could not be located in S3.") from exc
            raise

    def delete_object(self, key: str) -> None:
        self._client.delete_object(Bucket=self.bucket_name, Key=key)  # type: ignore[attr-defined]

    def object_exists(self, key: str) -> bool:
        from botocore.exceptions import ClientError

        try:
            self._client.head_object(Bucket=self.bucket_name, Key=key)  # type: ignore[attr-defined]
            return True
        except ClientError:
            return False

    def generate_presigned_download_url(
        self, key: str, *, expires_in: int = 120, filename: str | None = None
    ) -> str:
        params: dict[str, str] = {"Bucket": self.bucket_name, "Key": key}
        if filename:
            safe_fn = Path(filename).name.replace('"', "")
            params["ResponseContentDisposition"] = f'attachment; filename="{safe_fn}"'
        return str(
            self._client.generate_presigned_url(  # type: ignore[attr-defined]
                "get_object",
                Params=params,
                ExpiresIn=min(max(expires_in, 30), 900),
            )
        )


def build_storage_key(business_id: UUID, employee_id: UUID, filename: str) -> str:
    """Construct an unguessable tenant-scoped object storage key (zero PII)."""
    ext = Path(filename).suffix.lower()
    return f"businesses/{business_id}/employees/{employee_id}/documents/{uuid4().hex}{ext}"


_default_local_storage = LocalPrivateStorage()


def get_storage_backend() -> StorageBackend:
    """Return active private storage backend based on configuration."""
    from app.core.config import get_settings

    settings = get_settings()
    if settings.storage_backend == "s3" and settings.s3_bucket_name:
        return S3PrivateStorage(
            bucket_name=settings.s3_bucket_name,
            region=settings.s3_region,
            endpoint_url=settings.s3_endpoint_url,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=settings.s3_secret_access_key,
        )
    return _default_local_storage
