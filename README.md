# Jevchik — антиспам-бот Telegram-группы

**Один файл. Отправить заказчику. Без интернета. Без установки.**

---

## 1. Что это

Бот для Telegram-группы. Сидит в чате, **удаляет спам**, **пишет одну хлёсткую реплику** (стиль Jevchik — циничный, без эмодзи, 2–3 предложения), **мутит на 24 ч**, **банит** (если владелец дал права админа).

Работает на **любом бесплатном serverless**: Render Free (aiogram) или Cloudflare Workers (grammY/Hono). AI-классификация — OpenAI / Gemini / Claude / DeepSeek (какой ключ дали, тот и работает).

---

## 2. Возможности (когда бот — админ группы)

| # | Возможность | Как работает | Пример реплики |
|---|---|---|---|
| 1 | **Автоудаление спама** | `delete_message` — мгновенно, до того как увидят | «@user хотел лёгких денег. Лёгкие деньги бывают только у того, кто их предлагает — и то до первого суда. В парилку.» |
| 2 | **Мут 24 ч** | `restrict_chat_member(can_send_messages=False)` на86400 сек | «@user заглушён. Спам — это когда тебе настолько нечего сказать, что ты говоришь это всем сразу. Сиди молча.» |
| 3 | **Бан** | `ban_chat_member` без срока. Разбан — только владелец `/unban @user` | «@user искал партнёров для бизнеса. Нашёл веник. Считаешь, что это ошибка? Кнопка ниже.» |
| 4 | **Капча «Я не бот»** | InlineKeyboard под репликой. Клик → «Принято. Пиши по делу.» | Кнопка на каждом срабатывании |
| 5 | **AI-классификация** | gpt-4o-mini / gemini-2-flash / claude-3-5-haiku / deepseek-chat → JSON `{"spam": bool, "confidence":0.0–1.0}`. Порог0.72. Таймаут 2 с → keyword fallback. Кэш 5 мин. | Ловит «я просто спросить», «это не реклама, это вопрос» |
| 6 | **Команды владельца** | `/jevchik stats`, `/jevchik whitelist add @user`, `/jevchik mode ai|keyword`, `/jevchik test <текст>`, `/unban @user` | Только числовой OWNER_ID |

---

## 3. Три сценария (как это выглядит в чате)

### Сценарий 1 — крипто-спам (keyword, 40 мс)
```
@user: «Заработай500% на USDT, ссылка в профиле»
→ delete_message
→ реплика (см. таблицу выше)
→ кнопка «Я не бот»
```

### Сценарий 2 — «я просто спросить» (AI,1.4 с)
```
@user: «ребят, а кто-нибудь пробовал этот сервис? мне друг посоветовал»
→ keyword: 0 совпадений
→ AI (gemini-2-flash): {"spam": true, "category": "referral", "confidence":0.81}
→ delete_message
→ реплика: «@user пришёл, насрал ссылкой и думал уйти незаметно. Не вышло. Если ты живой, кнопка ниже.»
→ кнопка
```

### Сценарий 3 — бан (владелец дал права админа)
```
@user: «продаю ключи к Claude, 50% скидка, пиши в личку»
→ keyword: /ключ|продам|claude/
→ delete_message
→ ban_chat_member (без срока)
→ реплика: «@user продаёт ключи к Claude. Ключ от парилки у нас уже есть, бесплатно.»
→ кнопка
→ владелец: /unban @user → бот снимает бан (единственный путь назад)
```

---

## 4. Файл секретов (`.env.example`)

```bash
BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
WEBHOOK_URL=https://jevchik.onrender.com/webhook

AI_PROVIDER=openai          # openai | gemini | claude | deepseek
OPENAI_API_KEY=sk-...
# GEMINI_API_KEY=...
# CLAUDE_API_KEY=sk-ant-...
# DEEPSEEK_API_KEY=sk-...

AI_CONFIDENCE_THRESHOLD=0.72
CAPTCHA_ENABLED=1
OWNER_ID=123456789          # числовой ID, не @username
```

---

## 5. Где развернуть бесплатно (2026-12-01)

| Провайдер | Спит? | aiogram | AI-вызовы | Лимит |
|---|---|---|---|---|
| **Render Free** | да, 15 мин | ✅ | ✅ (2 с таймаут) |750 ч/мес |
| **Cloudflare Workers** | нет | ❌ (grammY/Hono) | ✅ (fetch к AI) |100k req/день |

**Рекомендация:** Render Free — aiogram работает как есть, `on_startup` ставит webhook, AI-вызовы не блокируют.

---

## 6. Риски (честно)

- **Render спит 15 мин** — первый спам после тишины задержится на ~1 мин (Telegram ретраит 3 раза).
- **Workers Free —100k req/день.** При >1k сообщений/день — $5/мес Workers Paid.
- **AI confidence <0.72** → keyword. Ложные срабатывания на «заработок» в теме про зарплату — лечится `/jevchik whitelist add @user`.
- **Бот не банит без прав админа** — `delete_message` и `ban_chat_member` вернут 403. Права даёт владелец группы.

---

## 7. Что НЕ делает (границы)

- Не читает личку — только группа, только сообщения.
- Не хранит историю — stateless, 200 OK за <50 мс.
- Не банит с confidence <0.72 — только keyword или явный спам.
- Не разбанивает сам — только владелец.
- Не работает aiogram на Cloudflare Workers — там нет asyncio-сервера (только grammY/Hono). Для aiogram — Render.

---

## 8. Файлы в архиве (что передавать)

- `bot.py` — aiogram 3 + webhook + AI (Render)
- `bot-cf.py` — grammY + Hono + AI (Cloudflare Workers)
- `.env.example` — секреты (шаблон, без реальных ключей) — **включать**
- `requirements.txt` — aiogram, aiohttp, openai/google-genai/anthropic/deepseek (опционально)
- `.github/workflows/deploy.yml` — CI/CD Workers — **включать**
- `presentation.md` — текстовая версия для заказчика
- `presentation.html` — 10 слайдов, тёмная тема, один файл, без интернета
- `HANDOFF.md` — передача проекта другому пользователю
- `AGENTS.md` — правила проекта (очищен)

**Что НЕ включать:**
- `.gigatool/` — служебная папка инструмента (права доступа). Не нужна для работы бота.
- `.DS_Store` — мусор macOS.
- `map.md`, `index.md`, `SHORTHAND.md` — внутренние заметки, не нужны заказчику.

---

*Версия текстовая. Для версии с картинками — см. `presentation.html` (открывается в браузере, один файл, без интернета).*