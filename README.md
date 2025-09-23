# Twitch Chat Reader

Pet‑проект для знакомства с Playwright. Читает чат выбранного канала на Twitch.

## Что делает
- Открывает `https://twitch.tv/<канал>/chat` через Playwright (Chromium)
- Отслеживает появление новых сообщений

## Требования
- Python 3.12+
- Установленные браузеры для Playwright (см. ниже)

## Установка и запуск
### Вариант A: через uv
```bash
uv sync
uv run playwright install chromium
uv run python main.py
```

### Вариант B: через pip
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python main.py
```
