"""Reply keyboard and welcome copy."""
WELCOME_TEXT = (
    "Привет! Отправьте мне голосовое, текст или документ.\n\n"
    "🎙 Голосовое — расшифрую и выделю главное.\n"
    "📝 Текст — кратко перескажу, отмечу даты и действия.\n"
    "📄 PDF, DOCX или TXT — подготовлю выжимку.\n\n"
    "Команды: /start, /help."
)

MODE_LABELS = {
    "brief": "Коротко",
    "tasks": "Задачи и даты",
    "simple": "Объяснить проще",
    "reply": "Подготовить ответ",
}


def mode_keyboard() -> list[dict]:
    buttons = [
        [{"type": "callback", "text": MODE_LABELS["brief"], "payload": "mode:brief"}],
        [{"type": "callback", "text": MODE_LABELS["tasks"], "payload": "mode:tasks"}],
        [{"type": "callback", "text": MODE_LABELS["simple"], "payload": "mode:simple"}],
        [{"type": "callback", "text": MODE_LABELS["reply"], "payload": "mode:reply"}],
    ]
    return [{"type": "inline_keyboard", "payload": {"buttons": buttons}}]
