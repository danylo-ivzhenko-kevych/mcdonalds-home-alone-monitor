# McDonald's Home Alone monitor

Перевіряє сторінки McDonald's Finland кожні 15 хвилин (GitHub Actions) і надсилає повідомлення в Telegram, коли позиція «Home Alone» є в наявності.

## Як працює

- `monitor.py` відкриває сторінку ресторану через Playwright, шукає «Home Alone» і маркери «немає в наявності» (`Loppuunmyyty`, `Ei saatavilla`, `Sold out`).
- Поточний стан і час перевірки зберігаються в `state.json`, який workflow комітить назад у репозиторій.
- Якщо товар є, Telegram-повідомлення приходить на кожному запуску (раз на 15 хвилин), поки він не зникне.

## Налаштування GitHub Secrets

Токен бота і chat ID не можна класти в код. Їх зберігаємо як Secrets:

1. Відкрийте репозиторій на GitHub.
2. Перейдіть у **Settings → Secrets and variables → Actions**.
3. Натисніть **New repository secret**.
4. Додайте два секрети:
   - `TELEGRAM_BOT_TOKEN` — токен від @BotFather (у форматі `123456:ABC...`).
   - `TELEGRAM_CHAT_ID` — ID чату, куди слати повідомлення.
5. Збережіть кожен секрет через **Add secret**. Після збереження значення більше не показується, тому якщо щось пішло не так, створіть секрет заново.

Для локального запуску скопіюйте `.env.example` у `.env` і заповніть ті самі значення. Файл `.env` у `.gitignore`, у репозиторій не потрапить.

## Локальний запуск

```bash
pip install -r requirements.txt
python -m playwright install chromium
set TELEGRAM_BOT_TOKEN=...   # Windows, або export у bash
set TELEGRAM_CHAT_ID=...
python monitor.py
```

## Налаштування

- Ресторани та URL — у списку `RESTAURANTS` в `monitor.py`. **Поки містить TODO-заглушки, їх треба замінити на реальні URL.**
- Розклад — `cron` у `.github/workflows/monitor.yml` (`*/15 * * * *`). GitHub може затримувати запуски на кілька хвилин.

## Безпека

- Репозиторій публічний: код, `state.json` і історія комітів видимі всім. Секрети не видимі, але не додавайте їх у код, issues чи коміти.
- Адреси, облікові дані та інші персональні дані в репозиторій не додаємо.
