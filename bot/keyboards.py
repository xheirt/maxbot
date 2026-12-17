"""Reply keyboard and welcome copy."""
WELCOME_TEXT = (
    "Привет! Отправьте мне голосовое, текст или документ.\n\n"
    "🎙 Голосовое — расшифрую и выделю главное.\n"
    "📝 Текст — кратко перескажу, отмечу даты и действия.\n"
    "📄 PDF, DOCX или TXT — подготовлю выжимку.\n\n"
    "Команды: /start, /help."
)

# MAX inline keyboard payload. Button callbacks are handled in handlers.py.
MAIN_KEYBOARD = {
    "type": "inline_keyboard",
    "payload": {
        "buttons": [[
            {"type": "callback", "text": "Кратко", "payload": "summarize"},
            {"type": "callback", "text": "Задачи и даты", "payload": "extract_tasks"},
        ]]
    },
}
