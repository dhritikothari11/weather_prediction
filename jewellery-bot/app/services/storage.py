"""
Storage service — Cloudflare R2 (S3-compatible).

Handles:
  - Upload raw bytes → R2 → return public CDN URL
  - Re-upload from external URL → R2 (for Replicate/Stability outputs)
"""
import logging
import httpx
import boto3
from botocore.config import Config
from app.config import settings

logger = logging.getLogger(__name__)

_s3 = None


def get_s3():
    global _s3
    if _s3 is None:
        _s3 = boto3.client(
            "s3",
            endpoint_url=settings.CLOUDFLARE_R2_ENDPOINT,
            aws_access_key_id=settings.CLOUDFLARE_R2_ACCESS_KEY,
            aws_secret_access_key=settings.CLOUDFLARE_R2_SECRET_KEY,
            config=Config(signature_version="s3v4"),
            region_name="auto",
        )
    return _s3


async def upload_to_r2(
    key: str,
    image_bytes: bytes | None = None,
    source_url: str | None = None,
) -> str:
    """
    Upload image to Cloudflare R2 and return public URL.

    Args:
        key: object key in the bucket (e.g. "catalogue/abc123.png")
        image_bytes: raw bytes to upload (optional)
        source_url: if provided, download from this URL first

    Returns:
        Public CDN URL of the uploaded image
    """
    try:
        if source_url and not image_bytes:
            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.get(source_url)
                r.raise_for_status()
                image_bytes = r.content

        s3 = get_s3()
        s3.put_object(
            Bucket=settings.CLOUDFLARE_R2_BUCKET,
            Key=key,
            Body=image_bytes,
            ContentType="image/png",
            CacheControl="public, max-age=604800",
        )

        # R2 public URL format
        public_url = f"{settings.CLOUDFLARE_R2_ENDPOINT}/{settings.CLOUDFLARE_R2_BUCKET}/{key}"
        logger.info("Uploaded to R2: %s", public_url)
        return public_url

    except Exception as exc:
        logger.exception("R2 upload failed: %s", exc)
        # Return source URL as fallback (will expire from Replicate/Stability)
        return source_url or ""
