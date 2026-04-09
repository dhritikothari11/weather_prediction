"""
Catalogue Generator — Production Pipeline
==========================================
Step 1  BRIA-RMBG 2.0 (Replicate) — clean alpha cutout
Step 2  Stability SDXL img2img     — composite + lighting
Step 3  Real-ESRGAN (Replicate)    — 2× upscale for print
Step 4  R2 upload + WhatsApp send
"""
import base64
import logging
import uuid

import httpx

from app.config import settings
from app.services.storage import upload_to_r2
from app.services.whatsapp import WhatsAppService

logger = logging.getLogger(__name__)

# ── Background catalogue ──────────────────────────────────────────────────────

BACKGROUNDS = {
    "bg_white": {
        "name": "White luxury studio",
        "prompt": (
            "professional jewellery product photography, pure white seamless background, "
            "soft diffused studio lighting from above-left, gentle drop shadow, "
            "luxury retail catalogue, 4K, ultra sharp, centered"
        ),
        "negative": "colorful bg, fabric texture, person, hands, blurry, watermark",
        "strength": 0.30,
        "cfg": 8.0,
    },
    "bg_velvet": {
        "name": "Velvet premium",
        "prompt": (
            "professional jewellery product photography on rich deep navy velvet fabric, "
            "luxurious texture background, soft directional studio light, elegant shadows, "
            "boutique catalogue, 4K, ultra sharp"
        ),
        "negative": "white bg, wrinkled, person, hands, blurry, plastic texture, watermark",
        "strength": 0.35,
        "cfg": 8.5,
    },
    "bg_festive": {
        "name": "Festive bridal",
        "prompt": (
            "professional jewellery product photography, Indian festive bridal theme, "
            "warm golden bokeh, softly blurred marigold and silk, rich red-gold tones, "
            "wedding collection catalogue, 4K, dreamy warm light"
        ),
        "negative": "sharp flowers, person, hands, white bg, blurry jewellery, watermark",
        "strength": 0.40,
        "cfg": 9.0,
    },
    "bg_marble": {
        "name": "Marble luxury",
        "prompt": (
            "professional jewellery product photography on white Carrara marble surface, "
            "subtle marble veins, hard light casting clean geometric shadow, "
            "international luxury brand, 4K, ultra sharp, architectural minimal"
        ),
        "negative": "person, hands, colorful, cluttered, blurry, watermark",
        "strength": 0.30,
        "cfg": 8.0,
    },
}

GLOBAL_NEG = (
    "ugly, deformed, extra jewellery, duplicate, person wearing, "
    "hands, fingers, pixelated, bad composition, text overlay, logo"
)


async def run_catalogue_job(
    phone: str,
    image_url: str,
    background_id: str,
    wa_service: WhatsAppService,
    jewellery_type: str = "jewellery",
) -> None:
    bg = BACKGROUNDS.get(background_id, BACKGROUNDS["bg_white"])
    logger.info("Catalogue | phone=%s bg=%s type=%s", phone, bg["name"], jewellery_type)

    try:
        await wa_service.send_text(phone, f"✂️ Removing background from your {jewellery_type}...")
        cutout_url = await _remove_background(image_url)
        if not cutout_url:
            raise RuntimeError("BG removal failed")

        await wa_service.send_text(phone, f"🖼️ Rendering *{bg['name']}* catalogue shot...")
        enhanced_url = await _generate_on_background(cutout_url, bg, jewellery_type)
        if not enhanced_url:
            raise RuntimeError("Composite generation failed")

        await wa_service.send_text(phone, "✨ Upscaling to print quality...")
        final_url = await _upscale(enhanced_url) or enhanced_url

        cdn_url = await upload_to_r2(key=f"catalogue/{uuid.uuid4()}.png", source_url=final_url)
        await wa_service.send_image_url(
            phone, cdn_url,
            caption=(
                f"✅ *{bg['name']}* — {jewellery_type.title()}\n\n"
                "Print-ready quality. Great for Instagram, website, and catalogues.\n"
                "_Send another image to generate a new style._"
            ),
        )
    except Exception as exc:
        logger.exception("Catalogue job error: %s", exc)
        await wa_service.send_text(
            phone,
            "❌ Catalogue generation failed. Please send a clear, well-lit photo and try again."
        )


async def _remove_background(image_url: str) -> str | None:
    """BRIA-RMBG 2.0 — returns PNG with alpha channel (transparent bg)."""
    try:
        import replicate
        out = await replicate.async_run(
            "bria-ai/rmbg-2.0",
            input={"image": image_url},
            api_token=settings.REPLICATE_API_TOKEN,
        )
        return str(out)
    except Exception as exc:
        logger.warning("BRIA failed, trying rembg: %s", exc)
        try:
            import replicate
            out = await replicate.async_run(
                "cjwbw/rembg:fb8af171cfa1616ddcf1242c851bbc4d4e0e5c4e0e2c4e0e5c4e0e2c4e0e5c4",
                input={"image": image_url},
                api_token=settings.REPLICATE_API_TOKEN,
            )
            return str(out)
        except Exception as e2:
            logger.error("Both bg removers failed: %s", e2)
            return None


async def _generate_on_background(cutout_url: str, bg: dict, jewellery_type: str) -> str | None:
    """SDXL img2img at low image_strength to preserve shape, regenerate context."""
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.get(cutout_url)
            r.raise_for_status()
            img_b64 = base64.b64encode(r.content).decode()

        prompt = f"{jewellery_type}, {bg['prompt']}"
        negative = f"{bg['negative']}, {GLOBAL_NEG}"

        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/image-to-image"
        headers = {"Authorization": f"Bearer {settings.STABILITY_API_KEY}", "Accept": "application/json"}
        data = {
            "text_prompts[0][text]": prompt,
            "text_prompts[0][weight]": "1",
            "text_prompts[1][text]": negative,
            "text_prompts[1][weight]": "-1",
            "init_image_mode": "IMAGE_STRENGTH",
            "image_strength": str(bg["strength"]),
            "cfg_scale": str(bg["cfg"]),
            "steps": "40",
            "samples": "1",
            "style_preset": "photographic",
        }
        files = {"init_image": ("jewel.png", base64.b64decode(img_b64), "image/png")}

        async with httpx.AsyncClient(timeout=120) as c:
            resp = await c.post(url, headers=headers, data=data, files=files)

        if resp.status_code != 200:
            logger.error("Stability error %s: %s", resp.status_code, resp.text[:200])
            return None

        artifacts = resp.json().get("artifacts", [])
        if not artifacts:
            return None

        img_bytes = base64.b64decode(artifacts[0]["base64"])
        return await upload_to_r2(key=f"catalogue/gen_{uuid.uuid4()}.png", image_bytes=img_bytes)

    except Exception as exc:
        logger.error("Composite generation error: %s", exc)
        return None


async def _upscale(image_url: str) -> str | None:
    """Real-ESRGAN 2× upscale. Non-fatal — caller uses original if this fails."""
    try:
        import replicate
        out = await replicate.async_run(
            "nightmareai/real-esrgan:42fed1c4974146d4d2414e2be2c5277c7fcf05fcc3a73abf41610695738c1d7b",
            input={"image": image_url, "scale": 2, "face_enhance": False},
            api_token=settings.REPLICATE_API_TOKEN,
        )
        return str(out)
    except Exception as exc:
        logger.warning("Upscale failed (non-fatal): %s", exc)
        return None
