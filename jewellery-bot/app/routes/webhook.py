"""
Webhook route — single entry point for all WhatsApp events.

Flow:
  1. GET  /webhook  → Meta verification handshake
  2. POST /webhook  → incoming messages, button replies, image uploads
"""
import logging
from fastapi import APIRouter, Request, Query, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse

from app.config import settings
from app.services.session import SessionService
from app.services.whatsapp import WhatsAppService
from app.services.message_router import route_message

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta webhook verification handshake."""
    if hub_mode == "subscribe" and hub_verify_token == settings.WA_VERIFY_TOKEN:
        logger.info("Webhook verified by Meta.")
        return PlainTextResponse(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receive all WhatsApp events.
    Process quickly, offload heavy work to background tasks.
    """
    body = await request.json()

    try:
        entry = body.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return {"status": "ok", "detail": "no messages"}

        for message in messages:
            wa_service = WhatsAppService()
            session_service = SessionService()
            background_tasks.add_task(
                route_message,
                message=message,
                wa_service=wa_service,
                session_service=session_service,
            )

    except Exception as exc:
        logger.exception("Webhook processing error: %s", exc)

    # Always return 200 to Meta immediately
    return {"status": "ok"}
