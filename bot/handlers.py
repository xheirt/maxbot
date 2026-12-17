"""Incoming MAX event routing."""
import logging
from typing import Any
from bot.ai_service import summarize, transcribe
from bot.keyboards import WELCOME_TEXT, mode_keyboard
from bot.max_api import send_message
from bot.media import attachment_url, download_file, extract_text

log = logging.getLogger("max_assistant")
LAST_SOURCE: dict[int, str] = {}

MODE_INSTRUCTIONS = {
    "brief": "Сделай короткую выжимку из 3–5 главных пунктов. Не добавляй фактов, которых нет в материале.",
    "tasks": "Извлеки задачи, даты/сроки и суммы. Структурируй списком: действие — срок — сумма (если есть). Если какого-то поля нет, не выдумывай его.",
    "simple": "Объясни содержание простыми словами, сохранив важные детали. Термины кратко поясни. Не добавляй фактов от себя.",
    "reply": "Подготовь вежливый черновик ответа на исходное сообщение или документ. Не выдумывай обстоятельств и не обещай того, чего нет в материале. Если не хватает данных, оставь короткие placeholders в квадратных скобках.",
}


def event_message(update: dict[str, Any]) -> dict[str, Any]:
    return update.get("message") or update.get("message_created", {}).get("message") or {}


def event_user_id(update: dict[str, Any], message: dict[str, Any]) -> int | None:
    sender = message.get("sender") or update.get("user") or (update.get("callback") or {}).get("user") or {}
    return sender.get("user_id") or update.get("user_id")


def text_content(message: dict[str, Any]) -> str:
    body = message.get("body") or {}
    return (body.get("text") or message.get("text") or "").strip()


async def handle_update(update: dict[str, Any]) -> None:
    if update.get("update_type") == "message_callback":
        await handle_callback(update)
        return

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
        LAST_SOURCE[user_id] = text[:50000]
        result = await summarize(text, MODE_INSTRUCTIONS["brief"])
        await send_message(user_id, result, mode_keyboard())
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
            if transcript:
                LAST_SOURCE[user_id] = transcript[:50000]
                summary = await summarize(transcript, MODE_INSTRUCTIONS["brief"])
                await send_message(user_id, "Расшифровка:\n\n" + transcript[:2500] + "\n\nКратко:\n" + summary, mode_keyboard())
            else:
                await send_message(user_id, "Речь не распознана. Попробуйте отправить аудио ещё раз.")
        else:
            extracted = extract_text(data, filename, mime)
            if not extracted:
                await send_message(user_id, "Текст не извлечён. Возможно, PDF содержит скан; OCR пока не поддерживается.")
                continue
            LAST_SOURCE[user_id] = extracted[:50000]
            summary = await summarize(extracted, MODE_INSTRUCTIONS["brief"])
            await send_message(user_id, summary, mode_keyboard())


async def handle_callback(update: dict[str, Any]) -> None:
    callback = update.get("callback") or {}
    user = callback.get("user") or {}
    user_id = user.get("user_id")
    payload = callback.get("payload", "")
    mode = payload.removeprefix("mode:")
    source = LAST_SOURCE.get(user_id)
    if not user_id or mode not in MODE_INSTRUCTIONS:
        return
    if not source:
        await send_message(user_id, "Не нашёл последний материал. Перешлите его ещё раз, пожалуйста.")
        return
    label = {
        "brief": "Коротко",
        "tasks": "Задачи и даты",
        "simple": "Объяснить проще",
        "reply": "Черновик ответа",
    }[mode]
    result = await summarize(source, MODE_INSTRUCTIONS[mode])
    await send_message(user_id, f"{label}:\n\n{result}", mode_keyboard())
