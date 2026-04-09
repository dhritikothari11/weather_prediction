# 💎 JewelBot — WhatsApp AI Assistant for Jewellery Businesses

A production-ready WhatsApp bot that lets jewellers offer AI-powered features to their customers — entirely through button-based interactions, no typing required.

---

## Features

| Feature | Description | AI Model |
|---|---|---|
| 📸 Jewellery Detection | Auto-detect ring / necklace / earring from image | Claude Haiku (vision) |
| 🖼️ Catalogue Generator | Professional product photos on 3 background styles | Stability AI SDXL img2img |
| 👗 Model Try-On | Place jewellery on a realistic human model | Replicate FLUX Kontext |
| 💎 Stone Recolor | Swap gemstone color (Ruby, Emerald, Sapphire, Diamond) | Stability AI inpainting |
| 💵 Diamond Calculator | Rapaport-based price estimate from 4C inputs | Built-in logic |

---

## Tech Stack

- **Backend**: Python 3.12 + FastAPI
- **Queue**: Redis + FastAPI BackgroundTasks (Celery for scale)
- **Image AI**: Stability AI SDXL + Replicate FLUX
- **Vision**: Claude Haiku (jewellery classification)
- **Storage**: Cloudflare R2 (S3-compatible, cheap egress)
- **Sessions**: Redis (30-min TTL per user)
- **WhatsApp**: Meta WhatsApp Cloud API

---

## Project Structure

```
jewellery-bot/
├── app/
│   ├── main.py                    # FastAPI app + lifespan
│   ├── config.py                  # All settings via env vars
│   ├── celery_app.py              # Celery for production scale
│   ├── routes/
│   │   ├── webhook.py             # /webhook GET (verify) + POST (events)
│   │   ├── diamond.py             # /api/diamond/estimate (REST)
│   │   └── health.py              # /health
│   ├── services/
│   │   ├── message_router.py      # Core routing logic
│   │   ├── whatsapp.py            # All WhatsApp API calls
│   │   ├── session.py             # Redis session management
│   │   ├── diamond_calculator.py  # Rapaport price engine
│   │   ├── jewellery_detector.py  # Claude vision classifier
│   │   ├── image_downloader.py    # WA media → R2 pipeline
│   │   └── storage.py             # Cloudflare R2 client
│   └── workers/
│       ├── catalogue.py           # Catalogue generation
│       ├── tryon.py               # Model try-on
│       └── recolor.py             # Gemstone recolor
├── tests/
│   └── test_core.py
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start

### 1. Clone & configure

```bash
git clone https://github.com/your-org/jewel-bot
cd jewel-bot
cp .env.example .env
# Edit .env with your API keys
```

### 2. Run locally with Docker

```bash
docker-compose up --build
```

This starts:
- `api` on port 8000
- `worker` (Celery)
- `redis` on port 6379

### 3. Expose webhook via ngrok (development)

```bash
ngrok http 8000
# Copy the https URL, e.g. https://abc123.ngrok.io
```

### 4. Configure Meta WhatsApp webhook

1. Go to [developers.facebook.com](https://developers.facebook.com)
2. Open your app → WhatsApp → Configuration
3. Set webhook URL: `https://abc123.ngrok.io/webhook`
4. Set verify token: value of `WA_VERIFY_TOKEN` in your `.env`
5. Subscribe to: `messages`

### 5. Test

```bash
pytest tests/ -v
```

Send a WhatsApp message to your test number. You should see:
- Text reply → "Please send an image..."
- Image → detected type + button menu

---

## API Routes

| Method | Path | Description |
|---|---|---|
| `GET` | `/webhook` | Meta webhook verification |
| `POST` | `/webhook` | All incoming WhatsApp events |
| `POST` | `/api/diamond/estimate` | Diamond price REST API |
| `GET` | `/health` | Health check |

### Diamond API example

```bash
curl -X POST https://your-domain.com/api/diamond/estimate \
  -H "Content-Type: application/json" \
  -d '{"carat": 1.5, "cut": "Excellent", "color": "G", "clarity": "VS1"}'
```

---

## WhatsApp UX Flow

```
User sends image
       ↓
Bot detects jewellery type (Claude Haiku)
       ↓
Bot shows 4 buttons:
  [Make Catalogue] [Put on Model] [Change Stone] [Diamond Price]
       ↓
User taps button
       ↓
  Catalogue → [White Studio] [Velvet Premium] [Festive Bridal]
  Change Stone → [Ruby] [Emerald] [Sapphire] [Diamond]
  Diamond Price → step-by-step text inputs (4 steps)
       ↓
~30–60 second processing
       ↓
Result image sent back via WhatsApp
```

---

## AI Prompt Engineering

### Catalogue — White Studio
```
ring, professional jewellery product photo on pure white background,
soft studio lighting, luxury fashion photography, 4K, high detail,
soft shadow underneath, centered, clean, catalogue quality
```

### Catalogue — Festive Bridal
```
necklace, professional jewellery product photo, festive bridal theme,
warm golden bokeh background, marigold flowers softly blurred,
rich indian wedding aesthetics, 4K, dreamy soft lighting
```

### Try-On
```
Beautiful Indian woman wearing ring jewellery on her hand, finger,
elegant pose, natural lighting, luxury fashion photography, 4K,
photorealistic, professional portrait, clean background
```

### Stone Recolor
```
Same jewellery piece, identical composition and metal,
but the gemstone is now a deep ruby red gemstone,
realistic gemstone reflections, accurate lighting,
photorealistic, luxury product photography
```

---

## Realism Tips

1. **image_strength 0.3–0.4** for catalogue (preserve shape, change background)
2. **image_strength 0.5–0.6** for stone recolor (change color but keep structure)
3. **cfg_scale 7–9** balances prompt adherence vs creativity
4. **steps 30–40** for Stability AI (higher = slower but sharper)
5. For try-on: use FLUX Kontext — it maintains object identity best
6. Add `soft shadow underneath` to all catalogue prompts for realism
7. Add `accurate gemstone reflections, caustic light` for stone recolor

---

## Scaling to Production

### Phase 1 (MVP — 0-100 users)
- FastAPI BackgroundTasks (already implemented)
- Single server, Redis for sessions
- Cloudflare R2 for storage

### Phase 2 (100-1000 users)
- Migrate to Celery workers (celery_app.py included)
- Deploy on Railway / Render / DigitalOcean
- Add rate limiting per phone number
- Supabase for user management + billing

### Phase 3 (1000+ users)
- Kubernetes with autoscaling workers
- Fine-tuned LoRA models for your client's jewellery style
- Dedicated GPU workers (RunPod / Modal)
- Admin dashboard with usage analytics

---

## SaaS Pricing Suggestion

| Plan | Price/month | Credits |
|---|---|---|
| Starter | ₹999 | 100 image generations |
| Professional | ₹2,999 | 500 image generations + try-on |
| Enterprise | ₹7,999 | Unlimited + custom style training |

---

## Environment Variables Reference

See `.env.example` for all required variables.

Key ones to set first:
1. `WA_ACCESS_TOKEN` — from Meta Developer Console
2. `WA_PHONE_NUMBER_ID` — from WhatsApp Business account
3. `STABILITY_API_KEY` — from stability.ai
4. `ANTHROPIC_API_KEY` — for jewellery detection
5. `CLOUDFLARE_R2_*` — for image storage

---

## License

MIT — use freely for your SaaS product.
