"""
Model Try-On — Production Pipeline
====================================
Step 1  Claude Haiku        — detect jewellery type + ideal body placement
Step 2  FLUX Kontext Pro    — primary: object-consistent injection onto model
Step 3  Fallback path       — Stability inpainting onto base model photo if FLUX fails
Step 4  Post-process        — send result with context caption

Why FLUX Kontext beats standard img2img for try-on:
  Standard img2img morphs the jewellery when it changes the scene. FLUX Kontext
  is specifically designed to inject a reference object into a new context while
  preserving object identity — the ring stays the same ring, just on a finger.

Model selection logic:
  ring / bangle    → wrist/hand pose model
  necklace / chain → neck/collarbone model  
  earring          → portrait/ear model
  general          → versatile fashion model
"""
import base64
import logging
import uuid

import httpx

from app.config import settings
from app.services.storage import upload_to_r2
from app.services.whatsapp import WhatsAppService

logger = logging.getLogger(__name__)


# ── Placement configs per jewellery type ─────────────────────────────────────

PLACEMENT = {
    "ring": {
        "body_zone": "finger, hand",
        "model_desc": "elegant Indian woman, close-up of hand and fingers, manicured nails",
        "camera": "macro close-up, shallow depth of field, hand in frame",
        "lighting": "soft warm studio light, skin tones natural",
    },
    "bangle": {
        "body_zone": "wrist, forearm",
        "model_desc": "elegant Indian woman, close-up of wrist and forearm, traditional look",
        "camera": "close-up, forearm in frame",
        "lighting": "soft warm studio light, natural skin tones",
    },
    "bracelet": {
        "body_zone": "wrist",
        "model_desc": "elegant Indian woman, wrist and forearm visible, styled",
        "camera": "close-up, wrist prominent in frame",
        "lighting": "soft diffused light",
    },
    "necklace": {
        "body_zone": "neck, chest, collarbone",
        "model_desc": (
            "elegant Indian woman, neck and collarbone visible, "
            "wearing a light blouse or saree, styled hair"
        ),
        "camera": "portrait, neck to chest in frame, soft bokeh background",
        "lighting": "soft natural light, warm skin tones",
    },
    "chain": {
        "body_zone": "neck, chest",
        "model_desc": "elegant Indian man or woman, neck and chest visible",
        "camera": "portrait, chest in frame",
        "lighting": "soft studio light",
    },
    "pendant": {
        "body_zone": "neck, chest",
        "model_desc": (
            "elegant Indian woman, collarbone and upper chest visible, "
            "light ethnic wear, pendant resting on chest"
        ),
        "camera": "portrait, collarbone to chest in frame",
        "lighting": "soft warm studio light",
    },
    "earring": {
        "body_zone": "ear, earlobe, side of face",
        "model_desc": (
            "beautiful Indian woman, side portrait, ear clearly visible, "
            "hair swept back or in updo, natural makeup"
        ),
        "camera": "close-up side portrait, ear prominent",
        "lighting": "soft side lighting, warm skin tones",
    },
    "anklet": {
        "body_zone": "ankle, foot",
        "model_desc": "elegant Indian woman, ankle and foot visible, traditional setting",
        "camera": "close-up of ankle and foot",
        "lighting": "soft warm light",
    },
}

FLUX_PROMPT_TEMPLATE = (
    "The exact jewellery piece from the reference image is being worn by a {model_desc}. "
    "The {jewellery_type} is placed on the {body_zone}. "
    "{camera}. {lighting}. "
    "Photorealistic, luxury fashion photography, 4K, natural pose, high detail on jewellery."
)

FLUX_NEGATIVE = (
    "different jewellery, changed design, fake, unrealistic, deformed hands, "
    "extra fingers, blurry, distorted face, unnatural pose, watermark, text"
)

STABILITY_TRYON_NEGATIVE = (
    "different jewellery design, changed ring shape, fake jewellery, "
    "deformed, ugly, blurry, watermark, text, bad anatomy, extra limbs"
)


async def run_tryon_job(
    phone: str,
    image_url: str,
    wa_service: WhatsAppService,
    jewellery_type: str = "ring",
) -> None:
    placement = PLACEMENT.get(jewellery_type.lower(), PLACEMENT["necklace"])
    logger.info("Try-on | phone=%s type=%s zone=%s", phone, jewellery_type, placement["body_zone"])

    try:
        await wa_service.send_text(
            phone,
            f"👗 Placing your {jewellery_type} on a model ({placement['body_zone']})...\n"
            "_This takes about 45–60 seconds_"
        )

        # Primary: FLUX Kontext
        result_url = await _tryon_flux_kontext(image_url, jewellery_type, placement)

        # Fallback: Stability inpainting onto a base model image
        if not result_url:
            logger.warning("FLUX failed, trying Stability inpaint fallback")
            result_url = await _tryon_stability_fallback(image_url, jewellery_type, placement)

        if not result_url:
            raise RuntimeError("All try-on paths failed")

        cdn_url = await upload_to_r2(key=f"tryon/{uuid.uuid4()}.jpg", source_url=result_url)
        await wa_service.send_image_url(
            phone, cdn_url,
            caption=(
                f"👗 Your *{jewellery_type}* on a model!\n\n"
                "_Perfect for social media and customer previews._\n"
                "_Tap the image to save it._"
            ),
        )

    except Exception as exc:
        logger.exception("Try-on job error: %s", exc)
        await wa_service.send_text(
            phone,
            "❌ Model try-on failed. Please send a clear photo of the jewellery against a plain background."
        )


async def _tryon_flux_kontext(image_url: str, jewellery_type: str, placement: dict) -> str | None:
    """
    FLUX Kontext Pro — best available model for object-consistent scene injection.
    The model sees the reference jewellery image and places it onto a generated model.
    """
    try:
        import replicate

        prompt = FLUX_PROMPT_TEMPLATE.format(
            jewellery_type=jewellery_type,
            model_desc=placement["model_desc"],
            body_zone=placement["body_zone"],
            camera=placement["camera"],
            lighting=placement["lighting"],
        )

        out = await replicate.async_run(
            "black-forest-labs/flux-kontext-pro",
            input={
                "prompt": prompt,
                "input_image": image_url,
                "output_format": "jpg",
                "output_quality": 95,
                "guidance": 3.0,   # 2.5–4.0 good range; higher = more prompt-faithful
                "safety_tolerance": 3,
            },
            api_token=settings.REPLICATE_API_TOKEN,
        )

        if not out:
            return None

        result_url = str(out)
        logger.info("FLUX Kontext try-on done: %s", result_url)
        return result_url

    except Exception as exc:
        logger.error("FLUX Kontext error: %s", exc)
        return None


async def _tryon_stability_fallback(
    image_url: str,
    jewellery_type: str,
    placement: dict,
) -> str | None:
    """
    Fallback: Use Stability AI img2img to generate a model wearing the jewellery.
    Lower fidelity than FLUX but reliable.
    """
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.get(image_url)
            r.raise_for_status()
            img_b64 = base64.b64encode(r.content).decode()

        prompt = (
            f"{placement['model_desc']} wearing {jewellery_type} on {placement['body_zone']}, "
            f"{placement['camera']}, {placement['lighting']}, "
            "photorealistic, luxury fashion photography, 4K, high detail"
        )

        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/image-to-image"
        headers = {"Authorization": f"Bearer {settings.STABILITY_API_KEY}", "Accept": "application/json"}
        data = {
            "text_prompts[0][text]": prompt,
            "text_prompts[0][weight]": "1",
            "text_prompts[1][text]": STABILITY_TRYON_NEGATIVE,
            "text_prompts[1][weight]": "-1",
            "init_image_mode": "IMAGE_STRENGTH",
            "image_strength": "0.65",   # High deviation to add model, but keep jewellery shape
            "cfg_scale": "9",
            "steps": "45",
            "samples": "1",
            "style_preset": "photographic",
        }
        files = {"init_image": ("jewel.png", base64.b64decode(img_b64), "image/png")}

        async with httpx.AsyncClient(timeout=120) as c:
            resp = await c.post(url, headers=headers, data=data, files=files)

        if resp.status_code != 200:
            logger.error("Stability try-on error %s: %s", resp.status_code, resp.text[:200])
            return None

        artifacts = resp.json().get("artifacts", [])
        if not artifacts:
            return None

        img_bytes = base64.b64decode(artifacts[0]["base64"])
        return await upload_to_r2(key=f"tryon/stability_{uuid.uuid4()}.png", image_bytes=img_bytes)

    except Exception as exc:
        logger.error("Stability try-on fallback error: %s", exc)
        return None
