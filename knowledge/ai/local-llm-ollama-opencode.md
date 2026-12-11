# Локальная LLM: Ollama + opencode на ноутбуке Наташи

Схема подключения локальной модели для приватной обработки данных (светофор 🔴/🟡 — всё остаётся на ноуте). Собрано 11.12.2026, всё проверено живыми тестами.

## Железо и ограничения

- ASUS ExpertBook B1502CGA: i3-N305 (8 ядер), Intel UHD Graphics (без выделенной VRAM), 8 ГБ RAM, ~13 ГБ свободно на диске.
- Модель работает на CPU: ~8 ток/с. «Размышляющие» модели (thinking) на этом железе непрактичны — 1956 токенов размышлений = 4,5 мин на простой вопрос.

## Что установлено

- **Ollama v0.40.21** — ставится через winget (`winget install Ollama.Ollama`), запускается при логине автоматически, живёт на `127.0.0.1:11434`.
- **Модель `qwen3.5:2b`** (2,7 ГБ) — свежая, русский ок, tools/thinking/vision. Скачивание: `ollama pull qwen3.5:2b`.
- Запуск вручную: `& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" run qwen3.5:2b --think=false` (флаг `--think=false` обязателен — без него модель думает!).

## Прокси-мост (важная деталь!)

**Проблема:** opencode общается с Ollama через OpenAI-совместимый `/v1/chat/completions`, а Ollama на этом endpoint **игнорирует** `think: false` (нативный `/api/chat` — уважает). Через `/v1` модель думает всегда: 104 сек против 4 сек.

**Решение:** `scripts/ollama-fast-proxy.mjs` (Node, без зависимостей, порт **8767**):
- принимает OpenAI-совместимые запросы (chat/completions, стрим SSE, tools) → переводит в нативный `/api/chat` с `think: false` → возвращает ответ в формате OpenAI.
- тесты: non-stream ✅, stream 12 чанков ✅, tool-calling ✅ (`get_weather({"city":"Минск"})`).

**Запуск:** скрыто при логине через `scripts/launch-ollama-proxy.vbs`, положенный в `C:\Users\...\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\`. (schtasks/Register-ScheduledTask без админ-прав — PermissionDenied, поэтому Startup-папка.)

## Подключение к opencode

`opencode.json` → `providers.local-fast` → `@opencode/ai/providers/openai-compatible` → baseURL `http://127.0.0.1:8767/v1`, модель-ключ `qwen3.5-2b` → `modelID qwen3.5:2b`, cost 0, limit 16384.

Наташа: перезапустить opencode → `/models` → «Локальная модель (приватная)». Основная облачная модель не тронута — переключение по задаче.

## Честные границы

- 2B-модель: черновики, суммаризация, группировка открытых ответов — да; сложный анализ, точные цифры — нет (для АОС-цифр Python-скрипты, см. knowledge/tools/python-scripts-env.md).
- Диск: заняты ~4,4 ГБ (Ollama + модель).
- Хвосты: старый бракованный экземпляр прокси на порту 8766 умрёт при перезагрузке (убивать из shell-инструмента нельзя — падает шелл).

## Уроки (для будущих сессий)

- **VBS + кириллица (11.12.2026, поймано после перезагрузки):** wscript.exe читает .vbs в ANSI (Windows-1251), а write-инструмент пишет UTF-8 — русский путь «Новый проект» превращается в мусор, Node не находит скрипт, автозапуск молча умирает (окно скрыто). Лечение: сохранять VBS в 1251 через `[IO.File]::WriteAllText($path, $content, [Text.Encoding]::GetEncoding(1251))`. Тот же жанр, что «COM + кириллица» в pptx-копилке.
- Node: `Uint8Array.toString()` возвращает список байтов («123,34,...»), а не текст — декодировать через `new TextDecoder().decode(part, {stream: true})`.
- Windows: `python` в PATH — заглушка Microsoft Store; проверять Python через `py` (см. knowledge/tools/python-scripts-env.md).
- Kill node-процессов из shell-инструмента opencode роняет сам инструмент (3 краха: Stop-Process, taskkill, schtasks+taskkill). Перезапуск процессов — через новый экземпляр на другом порту или перезагрузку.
- Установка задач планировщика (Register-ScheduledTask) без админ-прав — PermissionDenied; для текущего пользователя работать через папку Startup.
