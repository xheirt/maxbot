"""Incoming MAX event routing."""
import logging
from typing import Any
from bot.ai_service import summarize, transcribe
from bot.keyboards import WELCOME_TEXT
from bot.max_api import send_message
from bot.media import attachment_url, download_file, extract_text

log = logging.getLogger("max_assistant")


def event_message(update: dict[str, Any]) -> dict[str, Any]:
    return update.get("message") or update.get("message_created", {}).get("message") or {}


def event_user_id(update: dict[str, Any], message: dict[str, Any]) -> int | None:
    sender = message.get("sender") or update.get("user") or {}
    return sender.get("user_id") or update.get("user_id")


def text_content(message: dict[str, Any]) -> str:
    body = message.get("body") or {}
    return (body.get("text") or message.get("text") or "").strip()


async def handle_update(update: dict[str, Any]) -> None:
    message = event_message(update)
    user_id = event_user_id(update, message)
    if not user_id:
        log.warning("Update does not contain user_id")
        return

    text = text_content(message)
    if text.lower() in {"/start", "/help", "начать", "помощь"}:
        await send_message(user_id, WELCOME_TEXT)
        return
    if text:
        result = await summarize(text,
            "Сделай краткое резюме в нескольких пунктах. В конце укажи даты, суммы и действия, если они есть.")
        await send_message(user_id, result)
        return

    body = message.get("body") or {}
    attachments = body.get("attachments") or message.get("attachments") or []
    if not attachments:
        await send_message(user_id, "Пришлите голосовое, текст либо PDF/DOCX/TXT.")
        return

    for item in attachments:
        kind = (item.get("type") or "").lower()
        payload = item.get("payload") or {}
        filename = payload.get("name") or payload.get("filename") or "attachment"
        url = attachment_url(item)
        if not url:
            await send_message(user_id,
                "MAX не передал прямую ссылку на вложение в событии. "
                "Попробуйте переслать файл как документ; если повторится, загрузчик нужно адаптировать к JSON-событию вашего бота."
            )
            continue
        data, mime = await download_file(url)
        suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        is_audio = kind in {"audio", "voice"} or mime.startswith("audio/") or suffix in {
            "ogg", "opus", "mp3", "m4a", "wav", "webm"
        }
        if is_audio:
            transcript = await transcribe(data, filename, mime)
            await send_message(user_id, "Расшифровка:\n\n" + (transcript or "Речь не распознана."))
            if transcript:
                summary = await summarize(transcript,
                    "Кратко перескажи голосовое. Отдельно выпиши задачи, даты и суммы, если они есть.")
                await send_message(user_id, "Краткая выжимка:\n\n" + summary)
        else:
            extracted = extract_text(data, filename, mime)
            if not extracted:
                await send_message(user_id, "Текст не извлечён. Возможно, PDF содержит скан; OCR пока не поддерживается.")
                continue
            summary = await summarize(extracted,
                "Кратко перескажи документ, выдели ключевые пункты и перечисли даты, суммы и действия.")
            await send_message(user_id, summary)
