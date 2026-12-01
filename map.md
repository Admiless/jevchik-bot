# map.md
## 1. Карта
| Файл | Назначение |
|---|---|
| AGENTS.md | Правила |
| SHORTHAND.md | Команды (не проверен в текущем аудите) |
| HANDOFF.md | Фактическое состояние |
| README.md | Настройка и проверки |
| index.md / map.md | Навигация |
| bot.py | Python/aiogram/aiohttp |
| bot-cf.py | TypeScript/grammY/Hono |
| .env.example | Шаблон переменных |
| requirements.txt | Python-зависимости |
| tests/test_moderation.py | Python-фильтр |
| tests/moderation.test.mjs | JS-фильтр |
| presentation.md / presentation.html | Презентации (не проверены) |

## 2. Связи
Оба бота используют одинаковые по замыслу правила. Тесты извлекают функции из исходников без запуска Telegram. README и HANDOFF описывают запуск; index и map — навигацию.

## 3. Порядок чтения
AGENTS → HANDOFF → index → map → README → код и тесты.

## 4. Проверка
Команды в README. Сверить результаты обеих suites, конфигурацию webhook и отсутствие внешних вызовов в тестах.

## 5. Ограничения
Нет подтверждённой сборки Cloudflare, интеграционных тестов или активного AI. Капча и санкции отключены. deploy.yml не найден в main. Не менять AGENTS, SHORTHAND и презентации без отдельной причины.

Фирменные реплики Jevchik (включая ненормативную лексику) разрешены только после положительного результата фильтра; AI для реплик не используется.
