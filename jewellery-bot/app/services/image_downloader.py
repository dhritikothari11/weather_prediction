"""
Download images from WhatsApp CDN.

WhatsApp doesn't give you a direct URL — you must:
  1. Call graph API with the media ID to get the CDN URL
  2. Download the image using the access token
  3. Upload to your own storage (so it persists beyond 30 days)
"""
import logging
import uuid
import httpx

from app.config import settings
from app.services.storage import upload_to_r2

logger = logging.getLogger(__name__)

WA_MEDIA_URL = f"https://graph.facebook.com/{settings.WA_API_VERSION}"
HEADERS = {"Authorization": f"Bearer {settings.WA_ACCESS_TOKEN}"}


async def download_wa_image(media_id: str) -> str:
    """
    Resolve WhatsApp media ID to a public URL.
    Downloads from WA CDN and re-uploads to R2.
    Returns: permanent public URL
    """
    async with httpx.AsyncClient(timeout=30) as client:
        # Step 1: get media URL
        resp = await client.get(f"{WA_MEDIA_URL}/{media_id}", headers=HEADERS)
        resp.raise_for_status()
        media_url = resp.json()["url"]

        # Step 2: download actual image
        img_resp = await client.get(media_url, headers=HEADERS)
        img_resp.raise_for_status()
        image_bytes = img_resp.content

    # Step 3: upload to R2 for permanent storage
    key = f"uploads/{uuid.uuid4()}.jpg"
    public_url = await upload_to_r2(key=key, image_bytes=image_bytes)
    logger.info("WA image saved: %s", public_url)
    return public_url
