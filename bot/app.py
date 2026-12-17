"""FastAPI application and MAX webhook subscription endpoint."""
import logging
import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from bot.config import LOG_LEVEL, MAX_API, MAX_WEBHOOK_SECRET, PUBLIC_BASE_URL
from bot.max_api import headers
from bot.handlers import event_message, event_user_id, handle_update

logging.basicConfig(level=LOG_LEVEL)
log = logging.getLogger("max_assistant")
app = FastAPI(title="MAX Inbox Assistant", version="1.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(request: Request, supplied_secret: str | None = Header(default=None, alias="X-Max-Bot-Api-Secret")):
    if MAX_WEBHOOK_SECRET and supplied_secret != MAX_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")
    update = await request.json()
    if update.get("update_type") in {"message_created", "message_callback"}:
        try:
            await handle_update(update)
        except Exception:
            log.exception("Update handling failed")
            user_id = event_user_id(update, event_message(update))
            if user_id:
                try:
                    from bot.max_api import send_message
                    await send_message(user_id, "Не получилось обработать материал. Проверьте формат и попробуйте ещё раз.")
                except Exception:
                    log.exception("Could not send error reply")
    return {"ok": True}


@app.post("/subscribe")
async def subscribe() -> dict:
    if not PUBLIC_BASE_URL.startswith("https://"):
        raise HTTPException(status_code=400, detail="Укажите PUBLIC_BASE_URL с публичным HTTPS адресом")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{MAX_API}/subscriptions", headers=headers(),
            json={"url": f"{PUBLIC_BASE_URL}/webhook", "update_types": ["message_created", "message_callback", "bot_started"], "secret": MAX_WEBHOOK_SECRET},
        )
        response.raise_for_status()
        return response.json()
