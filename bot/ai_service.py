"""AI summarization and audio transcription."""
import tempfile
from pathlib import Path
from openai import AsyncOpenAI
from bot.config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_CHAT_MODEL, OPENAI_TRANSCRIPTION_MODEL, MAX_TEXT_CHARS

client = AsyncOpenAI(api_key=OPENAI_API_KEY or "not-configured", base_url=OPENAI_BASE_URL)


async def summarize(text: str, instruction: str) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError("Не заполнен OPENAI_API_KEY в .env")
    response = await client.chat.completions.create(
        model=OPENAI_CHAT_MODEL, temperature=0.2,
        messages=[
            {"role": "system", "content": (
                "Ты — аккуратный русскоязычный помощник. Используй только предоставленный материал. "
                "Не выдумывай факты. Сохраняй имена, даты и суммы точно; если что-то неясно — скажи об этом."
            )},
            {"role": "user", "content": f"{instruction}\n\nМатериал:\n{text[:MAX_TEXT_CHARS]}"},
        ],
    )
    return (response.choices[0].message.content or "Не удалось подготовить ответ.").strip()


async def transcribe(data: bytes, filename: str, mime: str) -> str:
    if not OPENAI_API_KEY:
        raise RuntimeError("Не заполнен OPENAI_API_KEY в .env")
    suffix = Path(filename).suffix or (".ogg" if "ogg" in mime else ".mp3")
    with tempfile.NamedTemporaryFile(suffix=suffix) as audio_file:
        audio_file.write(data)
        audio_file.flush()
        with open(audio_file.name, "rb") as source:
            result = await client.audio.transcriptions.create(
                model=OPENAI_TRANSCRIPTION_MODEL, file=source
            )
    return result.text.strip()
