"""MinIO storage service for dataset file upload/download."""

from minio import Minio
from app.config import get_settings


def get_minio_client() -> Minio:
    settings = get_settings()
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


def _ensure_bucket(client: Minio, bucket: str):
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)


def upload_file(path: str, data: bytes, content_type: str = "application/octet-stream"):
    """Upload data to MinIO at the given path."""
    client = get_minio_client()
    settings = get_settings()
    _ensure_bucket(client, settings.MINIO_BUCKET)
    from io import BytesIO
    client.put_object(
        settings.MINIO_BUCKET, path, BytesIO(data), len(data),
        content_type=content_type,
    )


def download_file(path: str) -> bytes:
    """Download file from MinIO. Returns bytes."""
    client = get_minio_client()
    settings = get_settings()
    response = client.get_object(settings.MINIO_BUCKET, path)
    data = response.read()
    response.close()
    response.release_conn()
    return data
