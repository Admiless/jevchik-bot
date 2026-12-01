# Jevchik — антиспам Telegram

Две реализации: Python/aiogram для Render и TypeScript/grammY/Hono для Cloudflare (историческое имя bot-cf.py). Текущий безопасный режим: фирменная язвительная реплика о вероятной рекламе, без удаления, мута и бана. Обычные сообщения, команды и сообщения ботов не классифицируются как спам автоматически. AI и капча отключены в основном обработчике.

## Настройка
Перед запуском задайте BOT_TOKEN, WEBHOOK_SECRET и для Python WEBHOOK_URL (HTTPS). Python регистрирует webhook при старте; Cloudflare требует отдельной регистрации Telegram webhook с тем же secret_token. Публичный /registerWebhook удалён. Без секрета webhook не работает. Не публикуйте реальные ключи.

## Проверки без API
```bash
python -m unittest discover -s tests -p 'test_*.py'
node --test tests/moderation.test.mjs
```
Тесты проверяют фильтры из исходников, не весь webhook. Для Python runtime нужны зависимости requirements.txt. Для Cloudflare нужен TypeScript entrypoint и конфигурация сборки с grammY/Hono; готовность деплоя не подтверждена.

Подробности: [HANDOFF](HANDOFF.md), [индекс](index.md), [карта](map.md).

Фирменные реплики Jevchik (включая ненормативную лексику) разрешены только после положительного результата фильтра; AI для реплик не используется.
