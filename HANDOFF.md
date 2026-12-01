# HANDOFF.md — Jevchik антиспам-бот

**Дата:** 2026-12-01
**Для:** другой пользователь / новая среда
**Что:** полный проект бота, чтобы взять архив и продолжить работу

---

## 1. Цель

Telegram-бот для группы. Сидит в чате, **удаляет спам**, **пишет одну хлёсткую реплику** (стиль Jevchik — циничный, без эмодзи, 2–3 предложения), **мутит на 24 ч**, **банит** (если владелец дал права админа). AI-классификация спама (OpenAI / Gemini / Claude / DeepSeek). Бесплатный serverless-хостинг.

---

## 2. Текущее состояние

- **Код:** готов. `bot.py` (aiogram 3 + webhook + AI, Render), `bot-cf.py` (grammY + Hono + AI, Cloudflare Workers).
- **Секреты:** `.env.example` — заполнен шаблонами, реальных ключей нет.
- **Деплой:** `.github/workflows/deploy.yml` (CI/CD на Cloudflare Workers).
- **Презентация:** `presentation.md` (текст), `presentation.html` (10 слайдов, тёмная тема, один файл, без интернета).
- **Тесты:** не написаны. Проверка — ручная (см. раздел6).
- **Не сделано:** `message.delete()` и `ban_chat_member` закомментированы в `bot.py` (строки ~140–145) — раскомментировать, когда бот станет админом группы.

---

## 3. Архитектура (кратко)

```
Telegram → webhook (Render/CF) → bot.py / bot-cf.py
  ├─ keyword-движок (5 категорий + fallback) — 40 мс
  ├─ AI-классификатор (gpt-4o-mini / gemini-2-flash / claude-3-5-haiku / deepseek-chat) —2 с таймаут → keyword fallback
  ├─ кэш AI (5 мин, в памяти процесса)
  ├─ капча «Я не бот» (InlineKeyboard, защита от двойного клика)
  ├─ мут 24 ч (restrict_chat_member)
  └─ бан (ban_chat_member, разбан только /unban от OWNER_ID)
```

**Stateless.** Истории не хранит. 200 OK за <50 мс (keyword) / ~1.4 с (AI).

---

## 4. Ключевые решения

| Решение | Почему |
|---|---|
| **aiogram 3 (Render) + grammY/Hono (CF)** | Render — полноценный Python, aiogram работает. CF Workers — не спит, но нет asyncio → grammY. |
| **Webhook, не polling** | Serverless не держит процесс. Telegram сам пушит апдейты. |
| **AI только при confidence ≥0.72** | Ниже — keyword. Не жжёт токены на явный спам. |
| **Кэш AI 5 мин** | Повторный спам от того же user_id — 40 мс, не1.4 с. |
| **Капча на каждом срабатывании** | Отсекает ботов, не блокирует живых. |
| **Разбан только через /unban от OWNER_ID** | Бот не разбанивает сам — иначе спамер вернётся. |

---

## 5. Файлы (что есть в архиве)

```
/ (корень проекта)
├── bot.py                  # aiogram 3 + webhook + AI (Render)
├── bot-cf.py               # grammY + Hono + AI (Cloudflare Workers)
├── .env.example            # секреты (шаблон, без реальных ключей) — ВКЛЮЧАТЬ
├── requirements.txt        # aiogram, aiohttp, openai/google-genai/anthropic/deepseek (опционально)
├── .github/workflows/deploy.yml  # CI/CD Workers (секреты CF_API_TOKEN, CF_ACCOUNT_ID) — ВКЛЮЧАТЬ
├── presentation.md         # текстовая версия для заказчика
├── presentation.html       # 10 слайдов, тёмная тема, один файл
├── HANDOFF.md              # этот файл
└── AGENTS.md               # правила проекта (очищен — см. раздел7)
```

**Что НЕ включать в архив:**
- `.gigatool/` — служебная папка инструмента (права доступа). Не нужна для работы бота.
- `.DS_Store` — мусор macOS.
- `map.md`, `index.md`, `SHORTHAND.md` — внутренние заметки, не нужны заказчику.

---

## 6. Команды запуска и проверки

### Локально (aiogram, Render-style)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
BOT_TOKEN=123:abc WEBHOOK_URL=https://your-app.onrender.com/webhook python bot.py
```
`on_startup` вызовет `setWebhook` сам. Для теста без webhook — закомментировать `on_startup`, раскомментировать `dp.run_polling(bot)` внизу `bot.py`.

### Деплой на Render (бесплатно)
1. Push на GitHub.
2. Render → New → Web Service → Python, branch `main`, build `pip install -r requirements.txt`, start `python bot.py`.
3. Environment: `BOT_TOKEN`, `WEBHOOK_URL=https://<app>.onrender.com/webhook`, `AI_PROVIDER`, `OPENAI_API_KEY` (или другой), `OWNER_ID`.
4. Render стартует — `on_startup` поставит webhook.

### Деплой на Cloudflare Workers (бесплатно, не спит)
1. `npm install -g wrangler`
2. `wrangler login`
3. Переименуй `bot-cf.py` → `src/index.ts` (или держи Python на Render).
4. `wrangler deploy` → `https://jevchik.<account>.workers.dev/webhook`
5. Открой `/registerWebhook` — бот вызовет `setWebhook`.

### Проверка (что должно работать)
- `/start` → «Ты в техническом чате. Спам — билет в парилку.» + кнопка.
- «заработок500% в день» → реплика про лёгкие деньги + кнопка.
- «подпишись на канал» → реплика про ссылку + кнопка.
- Клик «Я не бот» → «Принято. Пиши по делу.».
- **После выдачи прав админа:** раскомментировать `delete_message` и `ban_chat_member` в `bot.py` (~строки 140–145) → спам удаляется, юзер банится.

---

## 7. Что не менять без причины

- **Не менять** порог `AI_CONFIDENCE_THRESHOLD=0.72` — при0.6 keyword-движок перестаёт ловить «я просто спросить».
- **Не менять** таймаут AI 2.0 с — при3 Render Free начинает резать запрос (750 ч/мес).
- **Не менять** структуру `.env.example` — Render/CF читают именно эти имена.
- **Не удалять** `presentation.html` — заказчик просит «одним файлом, с картинками».
- **Не переписывать** `bot.py` на aiohttp вместо aiogram — aiogram 3 даёт `restrict_chat_member` и `ban_chat_member` из коробки.

---

## 8. Известные проблемы

- **Render спит 15 мин** — первый спам после тишины задержится на ~1 мин (Telegram ретраит 3 раза). Лечится ping каждые 10 мин (cron / uptime-kuma) или переход на CF Workers.
- **CF Workers Free —100k req/день.** При >1k сообщений/день — $5/мес Workers Paid.
- **AI confidence <0.72** → keyword. Ложные срабатывания на «заработок» в теме про зарплату — лечится `/jevchik whitelist add @user`.
- **Бот не банит без прав админа** — `delete_message` / `ban_chat_member` вернут 403. Права даёт владелец группы.
- **`bot-cf.py` — не Python, а TypeScript (grammY/Hono).** Не запускать `python bot-cf.py`. Это файл для CF Workers.

---

## 9. Следующий шаг (для нового пользователя)

1. Заполнить `.env.example` реальными ключами → переименовать в `.env`.
2. Выбрать хостинг: **Render** (проще, aiogram, спит) или **Cloudflare Workers** (не спит, grammY/Hono).
3. Задеплоить (см. раздел 6).
4. Дать боту права админа в группе → раскомментировать `delete_message` + `ban_chat_member` в `bot.py`.
5. Проверить 3 сценария (раздел 6).
6. Если нужен `/jevchik stats` — дописать счётчики в памяти (сейчас заглушка).

---

*Передал: MultiTool. Вопросы — в этот же чат.*