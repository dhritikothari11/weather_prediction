"""
WhatsApp Cloud API wrapper.
Handles all outbound calls: text, buttons, images, documents.
"""
import logging
import httpx
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

WA_BASE = f"https://graph.facebook.com/{settings.WA_API_VERSION}/{settings.WA_PHONE_NUMBER_ID}"
HEADERS = {
    "Authorization": f"Bearer {settings.WA_ACCESS_TOKEN}",
    "Content-Type": "application/json",
}


class WhatsAppService:

    async def _post(self, endpoint: str, payload: dict) -> dict:
        """Generic POST helper."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(f"{WA_BASE}/{endpoint}", json=payload, headers=HEADERS)
            if resp.status_code not in (200, 201):
                logger.error("WA API error %s: %s", resp.status_code, resp.text)
            return resp.json()

    async def send_text(self, phone: str, text: str) -> dict:
        """Send plain text message."""
        return await self._post("messages", {
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "text",
            "text": {"body": text, "preview_url": False},
        })

    async def send_image_url(self, phone: str, image_url: str, caption: Optional[str] = None) -> dict:
        """Send an image by URL."""
        payload = {
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "image",
            "image": {"link": image_url},
        }
        if caption:
            payload["image"]["caption"] = caption
        return await self._post("messages", payload)

    async def send_interactive_buttons(
        self,
        phone: str,
        body_text: str,
        buttons: list[dict],
        header_text: Optional[str] = None,
        footer_text: Optional[str] = None,
    ) -> dict:
        """
        Send interactive button message (max 3 buttons per WA limit).
        If more than 3 buttons, uses a list message instead.
        """
        if len(buttons) <= 3:
            return await self._send_button_message(phone, body_text, buttons, header_text, footer_text)
        else:
            return await self._send_list_message(phone, body_text, buttons, header_text, footer_text)

    async def _send_button_message(self, phone, body_text, buttons, header_text, footer_text):
        wa_buttons = [
            {"type": "reply", "reply": {"id": b["id"], "title": b["title"][:20]}}
            for b in buttons[:3]
        ]
        payload = {
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body_text},
                "action": {"buttons": wa_buttons},
            },
        }
        if header_text:
            payload["interactive"]["header"] = {"type": "text", "text": header_text}
        if footer_text:
            payload["interactive"]["footer"] = {"text": footer_text}
        return await self._post("messages", payload)

    async def _send_list_message(self, phone, body_text, buttons, header_text, footer_text):
        rows = [{"id": b["id"], "title": b["title"][:24]} for b in buttons]
        payload = {
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": body_text},
                "action": {
                    "button": "Choose option",
                    "sections": [{"title": "Options", "rows": rows}],
                },
            },
        }
        if footer_text:
            payload["interactive"]["footer"] = {"text": footer_text}
        return await self._post("messages", payload)

    async def mark_as_read(self, message_id: str) -> dict:
        return await self._post("messages", {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        })
