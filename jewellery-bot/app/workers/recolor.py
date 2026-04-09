"""
Gemstone Recolor — Production Pipeline
=======================================
Step 1  Claude Haiku vision  — locate gemstone bbox in the image
Step 2  SAM (Replicate)      — precise pixel-level gemstone mask
Step 3  Stability SDXL inpaint — repaint only the masked region
Step 4  Lighting fix prompt  — keep metal + reflections consistent
Step 5  R2 upload + WhatsApp send

Why SAM mask beats naive img2img:
  Naive img2img at high strength changes the gemstone but also bleeds
  into the metal, prongs, and halo. SAM gives a tight alpha mask so
  ONLY the stone pixels are touched — metal and diamonds stay pristine.

Fallback (when SAM is unavailable):
  SDXL img2img at strength=0.55 with a strong negative prompt protecting
  the metal. Less precise but works 80% of the time.
"""
import base64
import logging
import uuid
from dataclasses import dataclass

import httpx

from app.config import settings
from app.services.storage import upload_to_r2
from app.services.whatsapp import WhatsAppService

logger = logging.getLogger(__name__)


@dataclass
class StoneColor:
    display: str          # shown to user
    prompt: str           # injected into inpaint prompt
    lighting_hint: str    # color-specific lighting note

STONE_COLORS: dict[str, StoneColor] = {
    "stone_ruby": StoneColor(
        display="Ruby",
        prompt="deep vivid ruby red gemstone, transparent with rich internal fire, faceted",
        lighting_hint="warm red caustic light scattered on nearby metal",
    ),
    "stone_emerald": StoneColor(
        display="Emerald",
        prompt="rich vivid emerald green gemstone, deep saturated green, natural inclusions, faceted",
        lighting_hint="cool green caustic light on prongs",
    ),
    "stone_sapphire": StoneColor(
        display="Sapphire",
        prompt="deep royal blue sapphire gemstone, vivid cornflower blue, high clarity, faceted",
        lighting_hint="cool blue light reflected on metal prongs",
    ),
    "stone_diamond": StoneColor(
        display="White diamond",
        prompt="flawless white diamond, brilliant round cut, maximum sparkle, rainbow fire, faceted",
        lighting_hint="bright specular highlights, rainbow dispersion on prongs",
    ),
    "stone_yellow_diamond": StoneColor(
        display="Yellow diamond",
        prompt="fancy vivid yellow diamond, intense canary yellow, brilliant cut, high sparkle, faceted",
        lighting_hint="warm golden caustic light",
    ),
    "stone_pink_sapphire": StoneColor(
        display="Pink sapphire",
        prompt="vivid pink sapphire, hot pink, padparadscha tone, brilliant facets, high clarity",
        lighting_hint="warm pink light on metal",
    ),
    "stone_amethyst": StoneColor(
        display="Amethyst",
        prompt="deep purple amethyst gemstone, rich violet, transparent, faceted, brilliant cut",
        lighting_hint="cool purple reflected light on metal",
    ),
    "stone_black": StoneColor(
        display="Black diamond",
        prompt="black diamond gemstone, opaque jet black, brilliant facets, metallic sheen",
        lighting_hint="sharp specular highlights, dark ambient",
    ),
}

INPAINT_PROMPT_TEMPLATE = (
    "Jewellery with {stone_prompt}, photorealistic gemstone, "
    "accurate facets and reflections, {lighting_hint}, "
    "luxury jewellery photography, identical metal and setting"
)
INPAINT_NEGATIVE = (
    "changed metal color, changed ring shape, changed setting, blurry stone, "
    "dull gemstone, flat color, painted look, matte, low quality, watermark"
)


async def run_recolor_job(
    phone: str,
    image_url: str,
    stone_id: str,
    wa_service: WhatsAppService,
    jewellery_type: str = "ring",
) -> None:
    stone = STONE_COLORS.get(stone_id)
    if not stone:
        await wa_service.send_text(phone, "❌ Unknown stone type. Please try again.")
        return

    logger.info("Recolor | phone=%s stone=%s type=%s", phone, stone.display, jewellery_type)

    try:
        await wa_service.send_text(phone, f"🔍 Locating the gemstone in your {jewellery_type}...")
        mask_url = await _get_gemstone_mask(image_url, jewellery_type)

        if mask_url:
            await wa_service.send_text(phone, f"💎 Painting it *{stone.display}*...")
            result_url = await _inpaint_with_mask(image_url, mask_url, stone)
        else:
            # SAM unavailable — fall back to guided img2img
            logger.warning("SAM failed, using img2img fallback for stone recolor")
            await wa_service.send_text(phone, f"💎 Changing stone to *{stone.display}*...")
            result_url = await _recolor_via_img2img(image_url, stone, jewellery_type)

        if not result_url:
            raise RuntimeError("Both recolor paths failed")

        cdn_url = await upload_to_r2(key=f"recolor/{uuid.uuid4()}.png", source_url=result_url)
        await wa_service.send_image_url(
            phone, cdn_url,
            caption=(
                f"💎 *{stone.display}* on your {jewellery_type}\n\n"
                "_Tap to save. Want another stone color? Tap Change Stone again._"
            ),
        )

    except Exception as exc:
        logger.exception("Recolor job error: %s", exc)
        await wa_service.send_text(
            phone,
            "❌ Stone color change failed. Please try with a clearer, brighter photo."
        )


async def _get_gemstone_mask(image_url: str, jewellery_type: str) -> str | None:
    """
    Use SAM (Segment Anything Model) on Replicate to get a precise stone mask.
    We first ask Claude to locate the gemstone center point, then pass that
    as the SAM click-prompt for precise segmentation.
    """
    try:
        # 1. Ask Claude Haiku to find the approximate gemstone location
        stone_coords = await _locate_gemstone_with_claude(image_url)
        if not stone_coords:
            return None

        # 2. Run SAM with that click point
        import replicate
        out = await replicate.async_run(
            "facebookresearch/segment-anything-2:latest",
            input={
                "image": image_url,
                "point_coords": f"[[{stone_coords['x']}, {stone_coords['y']}]]",
                "point_labels": "[1]",  # 1 = foreground point
            },
            api_token=settings.REPLICATE_API_TOKEN,
        )
        mask_url = str(out) if out else None
        logger.info("SAM mask obtained: %s", mask_url)
        return mask_url

    except Exception as exc:
        logger.warning("SAM segmentation failed: %s", exc)
        return None


async def _locate_gemstone_with_claude(image_url: str) -> dict | None:
    """
    Ask Claude Haiku to return approximate [x%, y%] coordinates of the
    gemstone center within the image (0-100 percentage values).
    Returns {"x": int, "y": int} in pixel % coordinates or None.
    """
    try:
        import anthropic
        client = anthropic.AsyncAnthropic()
        msg = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=80,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "url", "url": image_url}},
                    {
                        "type": "text",
                        "text": (
                            "Where is the main gemstone or colored stone in this jewellery image? "
                            "Reply ONLY as JSON with percentage coordinates of the stone center: "
                            '{"x": 50, "y": 40} where x and y are 0-100 percent of image width/height. '
                            "If no gemstone is visible, reply: null"
                        ),
                    },
                ],
            }],
        )
        import json
        raw = msg.content[0].text.strip()
        if raw.lower() == "null":
            return None
        coords = json.loads(raw)
        logger.info("Gemstone located at: %s", coords)
        return coords
    except Exception as exc:
        logger.warning("Claude gemstone location failed: %s", exc)
        return None


async def _inpaint_with_mask(image_url: str, mask_url: str, stone: StoneColor) -> str | None:
    """Stability SDXL inpainting with SAM-provided mask — only repaints the stone."""
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            img_r = await c.get(image_url)
            img_r.raise_for_status()
            mask_r = await c.get(mask_url)
            mask_r.raise_for_status()

        img_b64 = base64.b64encode(img_r.content).decode()
        mask_b64 = base64.b64encode(mask_r.content).decode()

        prompt = INPAINT_PROMPT_TEMPLATE.format(
            stone_prompt=stone.prompt,
            lighting_hint=stone.lighting_hint,
        )

        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/image-to-image/masking"
        headers = {"Authorization": f"Bearer {settings.STABILITY_API_KEY}", "Accept": "application/json"}
        data = {
            "text_prompts[0][text]": prompt,
            "text_prompts[0][weight]": "1",
            "text_prompts[1][text]": INPAINT_NEGATIVE,
            "text_prompts[1][weight]": "-1",
            "mask_source": "MASK_IMAGE_WHITE",  # white = repaint area
            "cfg_scale": "10",
            "steps": "40",
            "samples": "1",
        }
        files = {
            "init_image": ("init.png", base64.b64decode(img_b64), "image/png"),
            "mask_image": ("mask.png", base64.b64decode(mask_b64), "image/png"),
        }

        async with httpx.AsyncClient(timeout=120) as c:
            resp = await c.post(url, headers=headers, data=data, files=files)

        if resp.status_code != 200:
            logger.error("Stability inpaint error %s: %s", resp.status_code, resp.text[:200])
            return None

        artifacts = resp.json().get("artifacts", [])
        if not artifacts:
            return None

        img_bytes = base64.b64decode(artifacts[0]["base64"])
        return await upload_to_r2(key=f"recolor/inpaint_{uuid.uuid4()}.png", image_bytes=img_bytes)

    except Exception as exc:
        logger.error("Inpainting error: %s", exc)
        return None


async def _recolor_via_img2img(image_url: str, stone: StoneColor, jewellery_type: str) -> str | None:
    """
    Fallback when SAM is unavailable.
    img2img at strength=0.55 — enough to change stone color, low enough to
    preserve metal shape. Uses strong negative to protect metal.
    """
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.get(image_url)
            r.raise_for_status()
            img_b64 = base64.b64encode(r.content).decode()

        prompt = (
            f"{jewellery_type} with {stone.prompt}, "
            f"photorealistic, {stone.lighting_hint}, "
            "luxury jewellery photography, identical metal and prongs"
        )
        negative = f"{INPAINT_NEGATIVE}, changed jewellery design, different ring style"

        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/image-to-image"
        headers = {"Authorization": f"Bearer {settings.STABILITY_API_KEY}", "Accept": "application/json"}
        data = {
            "text_prompts[0][text]": prompt,
            "text_prompts[0][weight]": "1",
            "text_prompts[1][text]": negative,
            "text_prompts[1][weight]": "-1",
            "init_image_mode": "IMAGE_STRENGTH",
            "image_strength": "0.55",
            "cfg_scale": "10",
            "steps": "40",
            "samples": "1",
            "style_preset": "photographic",
        }
        files = {"init_image": ("jewel.png", base64.b64decode(img_b64), "image/png")}

        async with httpx.AsyncClient(timeout=120) as c:
            resp = await c.post(url, headers=headers, data=data, files=files)

        if resp.status_code != 200:
            logger.error("Fallback recolor error %s: %s", resp.status_code, resp.text[:200])
            return None

        artifacts = resp.json().get("artifacts", [])
        if not artifacts:
            return None

        img_bytes = base64.b64decode(artifacts[0]["base64"])
        return await upload_to_r2(key=f"recolor/img2img_{uuid.uuid4()}.png", image_bytes=img_bytes)

    except Exception as exc:
        logger.error("Fallback recolor error: %s", exc)
        return None
