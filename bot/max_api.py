"""MAX API client helpers."""
import asyncio
import httpx
from bot.config import MAX_API, MAX_BOT_TOKEN


def headers() -> dict[str, str]:
    if not MAX_BOT_TOKEN:
        raise RuntimeError("Заполните MAX_BOT_TOKEN в .env")
    return {"Authorization": MAX_BOT_TOKEN, "Content-Type": "application/json"}


async def send_message(user_id: int, text: str, attachments: list[dict] | None = None) -> None:
    # MAX message body limit; keep a margin and respect 2 messages/sec per dialog.
    chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)] or ["Готово."]
    async with httpx.AsyncClient(timeout=30) as client:
        for index, chunk in enumerate(chunks):
            response = await client.post(
                f"{MAX_API}/messages", headers=headers(),
                params={"user_id": user_id},
                json={"text": chunk, **({"attachments": attachments} if index == len(chunks) - 1 and attachments else {})},
            )
            response.raise_for_status()
            body = response.json()
            if body.get("success") is False:
                raise RuntimeError(f"Ошибка MAX API: {body.get('code', 'unknown')}")
            await asyncio.sleep(0.55)
