# Python на ноутбуке Наташи (Windows)

Проверено 11.12.2026.

## Главное

- **Python 3.14.4 установлен.** Запускать через `py` (py launcher), версия `py 3.14.4`, -V:3.14 [-64].
- **Ловушка:** `python` / `python3` в PATH — заглушка Microsoft Store (`C:\Users\...\WindowsApps\python.exe`). Она не запускает Python и выдаёт ложный негатив при проверке (`python --version` → False). **Всегда проверять и запускать через `py`**, не через `python`.
- Папки `C:\Python*`, `C:\Program Files\Python*` отсутствуют — интерпретатор лежит где-то в стандартном пользовательском месте py launcher; ищется автоматически при вызове `py`.

## Готовые скрипты (scripts/)

Готовые утилиты уже есть — **сначала искать тут**, новый скрипт писать только если готового нет (см. Guardrails в AGENTS.md).

Ключевые:

| Скрипт | Что делает |
|---|---|
| `scripts/vacancy_monitor.py`, `collect_vacancies.py`, `fresh_vacancies.py` | Мониторинг и сбор вакансий |
| `scripts/funnel.py` | Воронка |
| `scripts/generate_digest.py` | Генерация дайджеста |
| `scripts/build_resume_docx.py` | Резюме → DOCX |
| `scripts/convert_md_to_docx.py` | Markdown → DOCX |
| `scripts/transcribe/` | Транскрибация аудио/видео (Whisper), **свой .venv** внутри папки |
| `scripts/create_*_xlsx.py` | Генерация Excel (стилист, планы и т.д.) |
| `scripts/fix_typos.py`, `delete_gmail.py`, `check_email_rows.py` | Почта и правки |
| `scripts/excel_recalc.ps1` | Пересчёт Excel (PowerShell) |

## Применение

- Для локальной обработки чувствительных данных (например АОС): `py script.py` — данные не покидают ноутбук.
- Если скрипту нужны пакеты — проверять venv проекта или `py -m pip install` аккуратно (диск на ноутбуке ограничен, ~13 ГБ свободно на 11.12.2026).
