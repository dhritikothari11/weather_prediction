"""
Jewellery type detector.
Uses Claude claude-haiku-4-5 (fast + cheap) to classify the jewellery type from an image.
Falls back to "jewellery" if detection fails.
"""
import logging
import httpx

logger = logging.getLogger(__name__)

VALID_TYPES = {"ring", "necklace", "earring", "bracelet", "pendant", "bangle", "chain", "anklet"}


async def detect_jewellery_type(image_url: str) -> str:
    """
    Classify jewellery type using Claude's vision.
    Returns one of: ring, necklace, earring, bracelet, pendant, bangle, chain, anklet, jewellery
    """
    try:
        import anthropic
        client = anthropic.AsyncAnthropic()

        message = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=50,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {"type": "url", "url": image_url},
                        },
                        {
                            "type": "text",
                            "text": (
                                "What type of jewellery is this? "
                                "Reply with ONLY one word from this list: "
                                "ring, necklace, earring, bracelet, pendant, bangle, chain, anklet. "
                                "If unsure, reply: jewellery"
                            ),
                        },
                    ],
                }
            ],
        )
        detected = message.content[0].text.strip().lower()
        logger.info("Detected jewellery type: %s", detected)
        return detected if detected in VALID_TYPES else "jewellery"

    except Exception as exc:
        logger.warning("Jewellery detection failed: %s", exc)
        return "jewellery"
