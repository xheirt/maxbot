# MAX Inbox Assistant

Личный бот MAX на Python: принимает текст, голосовые и документы, возвращает резюме, транскрипт и ключевые даты/действия. В групповые чаты не добавляется.

## Структура проекта

- `main.py` — точка запуска приложения.
- `bot/config.py` — переменные окружения и настройки.
- `bot/app.py` — FastAPI, health-check, webhook и регистрация webhook в MAX.
- `bot/handlers.py` — обработка событий и маршрутизация входящих сообщений.
- `bot/max_api.py` — отправка сообщений через MAX Bot API.
- `bot/ai_service.py` — выжимка текста и транскрибация аудио.
- `bot/media.py` — скачивание вложений и извлечение текста из PDF/DOCX/TXT.
- `bot/keyboards.py` — текст приветствия и заготовка клавиатуры.

## Установка

Нужны Python 3.11+, токен MAX, ключ совместимого AI API с поддержкой Chat Completions и Audio Transcriptions и публичный HTTPS сервер для webhook.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Заполните `.env`: `MAX_BOT_TOKEN`, `MAX_WEBHOOK_SECRET`, `PUBLIC_BASE_URL` и `OPENAI_API_KEY`. Для webhook secret используйте от 5 до 256 символов из букв, цифр, `_` и `-`. Не публикуйте `.env`.

Можно заменить `OPENAI_BASE_URL` и модели на совместимого провайдера; проверьте доступность обеих функций и названия моделей.

## Запуск

```powershell
python main.py
```

Либо `uvicorn bot.app:app --host 0.0.0.0 --port 8000`. Health-check: `/health`. Локальный адрес недоступен MAX; production webhook должен быть доступен публично по HTTPS на порту 443. После развёртывания задайте публичный корневой URL в `.env` и выполните:

```powershell
Invoke-RestMethod -Method Post https://your-domain.example/subscribe
```

Webhook обрабатывает запрос синхронно и должен ответить MAX за 30 секунд. Для длинных аудио и production-нагрузки нужно вынести обработку в очередь.

## Сценарии

- Текст → краткое резюме и важные даты/суммы/действия.
- Голосовое → транскрипт и выжимка.
- PDF/DOCX/TXT → содержание и ключевые пункты.

## Ограничения

- Скачивание медиа зависит от прямой HTTPS-ссылки в JSON update MAX. Если MAX возвращает только токен или иную структуру, адаптируйте `bot/media.py` по фактическому событию.
- PDF поддерживается, если в нём есть текстовый слой; OCR сканов нет.
- Таблицы DOCX не извлекаются.
- Файлы передаются внешнему AI-провайдеру; проверьте его политику до отправки чувствительных материалов.
