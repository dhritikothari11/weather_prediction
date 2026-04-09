"""
Message router — all three image feature flows.

Button layout:
  After image received:
    [Make Catalogue] [Put on Model] [Change Stone]

  Catalogue sub-menu (background choice):
    [White Studio] [Velvet Premium] [Festive Bridal] [Marble Luxury]

  Stone sub-menu (color choice):
    [Ruby] [Emerald] [Sapphire] [White Diamond]
    [Yellow Diamond] [Pink Sapphire] [Amethyst] [Black Diamond]

WhatsApp button limits:
  - Buttons (reply buttons): max 3 per message
  - Lists: max 10 rows, better for 4+ options
  → Catalogue backgrounds and stone colors use list messages
"""
import logging

from app.services.session import SessionService, UserState
from app.services.whatsapp import WhatsAppService
from app.services.image_downloader import download_wa_image
from app.services.jewellery_detector import detect_jewellery_type
from app.workers.catalogue import run_catalogue_job, BACKGROUNDS
from app.workers.tryon import run_tryon_job
from app.workers.recolor import run_recolor_job, STONE_COLORS

logger = logging.getLogger(__name__)

# ── Button / list definitions ─────────────────────────────────────────────────

MAIN_BUTTONS = [
    {"id": "btn_catalogue", "title": "Make Catalogue"},
    {"id": "btn_tryon",     "title": "Put on Model"},
    {"id": "btn_stone",     "title": "Change Stone"},
]

BACKGROUND_ROWS = [
    {"id": "bg_white",   "title": "White luxury studio"},
    {"id": "bg_velvet",  "title": "Velvet premium"},
    {"id": "bg_festive", "title": "Festive bridal"},
    {"id": "bg_marble",  "title": "Marble luxury"},
]

STONE_ROWS = [
    {"id": "stone_ruby",          "title": "Ruby"},
    {"id": "stone_emerald",       "title": "Emerald"},
    {"id": "stone_sapphire",      "title": "Sapphire"},
    {"id": "stone_diamond",       "title": "White diamond"},
    {"id": "stone_yellow_diamond","title": "Yellow diamond"},
    {"id": "stone_pink_sapphire", "title": "Pink sapphire"},
    {"id": "stone_amethyst",      "title": "Amethyst"},
    {"id": "stone_black",         "title": "Black diamond"},
]


# ── Top-level router ──────────────────────────────────────────────────────────

async def route_message(
    message: dict,
    wa_service: WhatsAppService,
    session_service: SessionService,
) -> None:
    """Route every incoming WhatsApp message to the correct handler."""
    try:
        phone = message.get("from")
        msg_type = message.get("type")
        session = await session_service.get(phone)

        if msg_type == "image":
            await _handle_image(phone, message, session, wa_service, session_service)
        elif msg_type == "interactive":
            await _handle_interactive(phone, message, session, wa_service, session_service)
        else:
            await wa_service.send_text(
                phone,
                "👋 Welcome to JewelBot!\n\n"
                "Send a photo of any jewellery piece to get started.\n"
                "_We'll help you create catalogue shots, model try-ons, and stone color previews._"
            )
    except Exception as exc:
        logger.exception("route_message crash for %s: %s", message.get("from"), exc)
        try:
            await wa_service.send_text(
                message.get("from"),
                "❌ Something went wrong. Please try again!"
            )
        except Exception:
            pass


# ── Image received ────────────────────────────────────────────────────────────

async def _handle_image(phone, message, session, wa_service, session_service):
    image_id = message["image"]["id"]

    await wa_service.send_text(phone, "📸 Got it! Analysing your jewellery...")

    # Download + save permanently (WA URLs expire)
    image_url = await download_wa_image(image_id)

    # Identify jewellery type using Claude Haiku vision
    jewellery_type = await detect_jewellery_type(image_url)

    # Persist in session
    await session_service.set(phone, {
        "state": UserState.IMAGE_RECEIVED,
        "image_url": image_url,
        "jewellery_type": jewellery_type,
    })

    type_emoji = {
        "ring": "💍", "necklace": "📿", "earring": "✨",
        "bracelet": "📿", "bangle": "💫", "pendant": "🔮",
        "anklet": "✨", "chain": "🔗",
    }.get(jewellery_type, "💎")

    await wa_service.send_interactive_buttons(
        phone=phone,
        body_text=(
            f"{type_emoji} Detected: *{jewellery_type.title()}*\n\n"
            "What would you like to do with this piece?"
        ),
        buttons=MAIN_BUTTONS,
        footer_text="JewelBot — AI for jewellery businesses",
    )


# ── Interactive (buttons + list selections) ───────────────────────────────────

async def _handle_interactive(phone, message, session, wa_service, session_service):
    interactive = message.get("interactive", {})
    itype = interactive.get("type")

    if itype == "button_reply":
        button_id = interactive["button_reply"]["id"]
    elif itype == "list_reply":
        button_id = interactive["list_reply"]["id"]
    else:
        await wa_service.send_text(phone, "Please send a jewellery image to start. 💎")
        return

    image_url = session.get("image_url")
    jewellery_type = session.get("jewellery_type", "jewellery")

    # Guard: must have an image in session for all features
    if not image_url:
        await wa_service.send_text(phone, "Please send a jewellery photo first! 📸")
        return

    # ── Main menu buttons ──────────────────────────────────────────────────────

    if button_id == "btn_catalogue":
        await wa_service.send_interactive_buttons(
            phone=phone,
            body_text=(
                "🖼️ *Catalogue Generator*\n\n"
                "Choose a background style for your product photo:"
            ),
            buttons=BACKGROUND_ROWS,   # 4 items → auto-becomes list
        )

    elif button_id == "btn_tryon":
        # Launch directly — no sub-menu needed
        await run_tryon_job(
            phone=phone,
            image_url=image_url,
            wa_service=wa_service,
            jewellery_type=jewellery_type,
        )

    elif button_id == "btn_stone":
        await wa_service.send_interactive_buttons(
            phone=phone,
            body_text=(
                "💎 *Stone Color Change*\n\n"
                "Choose the gemstone color you want:"
            ),
            buttons=STONE_ROWS,        # 8 items → auto-becomes list
        )

    # ── Background selections (catalogue) ──────────────────────────────────────

    elif button_id in BACKGROUNDS:
        bg_name = BACKGROUNDS[button_id]["name"]
        await wa_service.send_text(
            phone,
            f"⚙️ Generating your *{bg_name}* catalogue image...\n_Usually takes 30–50 seconds._"
        )
        await run_catalogue_job(
            phone=phone,
            image_url=image_url,
            background_id=button_id,
            wa_service=wa_service,
            jewellery_type=jewellery_type,
        )

    # ── Stone color selections ─────────────────────────────────────────────────

    elif button_id in STONE_COLORS:
        stone = STONE_COLORS[button_id]
        await wa_service.send_text(
            phone,
            f"🔍 Locating gemstone and changing to *{stone.display}*...\n_Usually takes 30–45 seconds._"
        )
        await run_recolor_job(
            phone=phone,
            image_url=image_url,
            stone_id=button_id,
            wa_service=wa_service,
            jewellery_type=jewellery_type,
        )

    else:
        # Unknown button — show main menu again
        await wa_service.send_interactive_buttons(
            phone=phone,
            body_text="What would you like to do with your jewellery?",
            buttons=MAIN_BUTTONS,
        )
