import asyncio
import os
import re
import time
import hashlib
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "") + WEBHOOK_PATH
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")
AI_THRESHOLD = float(os.getenv("AI_CONFIDENCE_THRESHOLD", "0.72"))
CAPTCHA_ENABLED = int(os.getenv("CAPTCHA_ENABLED", "1"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ── кэши (stateless, в памяти процесса) ──
_mute_until = {}   # user_id -> epoch сек
_captcha_clicked = set()  # user_id (защита от двойного клика)
_ai_cache = {}      # (user_id, text_hash) -> (spam, category, confidence, ts)

# ── keyword-движок (fallback и быстрый путь) ──
def jevchik_reply(text: str, user: str) -> str:
    t = (text or "").lower()
    u = user or "аноним"

    if any(k in t for k in ["usdt", "крипт", "заработок", "инвест", "доход", "пассив"]):
        return f"{u} хотел лёгких денег. Лёгкие деньги бывают только у того, кто их предлагает — и то до первого суда. В парилку."
    if any(k in t for k in ["канал", "подпишись", "реферал", "ссылк", "реклам"]):
        return f"{u} пришёл, насрал ссылкой и думал уйти незаметно. Не вышло. Если ты живой, кнопка ниже."
    if any(k in t for k in ["бот", "нейросет", "gpt", "сгенерир"]):
        return f"{u} пишет так, будто его сгенерировали в2019-м на сломанной GPT-2. Парилка."
    if any(k in t for k in ["ключ", "аккаунт", "продам", "дешевле", "официа"]):
        return f"{u} продаёт ключи к Claude. Ключ от парилки у нас уже есть, бесплатно."
    if any(k in t for k in ["дело", "одно дело", "партнёр", "бизнес"]):
        return f"{u} искал партнёров для бизнеса. Нашёл веник. Считаешь, что это ошибка? Кнопка ниже."
    return f"{u} зашёл с сообщением, которое прожило меньше, чем его совесть. То есть нисколько."

# ── AI-классификатор (2 с таймаут, fallback на keyword) ──
async def classify_with_ai(text: str, user: str) -> tuple[bool, str, float]:
    """Возвращает (spam, category, confidence). Если AI не ответил за2 с — (False, 'timeout', 0.0)."""
    text_hash = hashlib.md5(text.encode()).hexdigest()[:12]
    key = (user, text_hash)
    now = time.time()
    if key in _ai_cache and now - _ai_cache[key][3] < 300:
        return _ai_cache[key][:3]

    prompt = (
        "Ты антиспам-модератор технического Telegram-чата. Ответь ТОЛЬКО JSON: "
        '{"spam": true/false, "category": "crypto|referral|bot|sale|other", "confidence":0.0-1.0}. '
        f"Текст: {text[:200]}"
    )
    try:
        if AI_PROVIDER == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            r = await asyncio.wait_for(client.chat.completions.create(
                model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}],
                max_tokens=60, temperature=0
            ), timeout=2.0)
            import json
            data = json.loads(r.choices[0].message.content)
        elif AI_PROVIDER == "gemini":
            from google import genai
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
            r = await asyncio.wait_for(client.models.generate_content(
                model="gemini-2.0-flash", contents=prompt
            ), timeout=2.0)
            import json
            data = json.loads(r.text)
        elif AI_PROVIDER == "claude":
            from anthropic import AsyncAnthropic
            client = AsyncAnthropic(api_key=os.getenv("CLAUDE_API_KEY"))
            r = await asyncio.wait_for(client.messages.create(
                model="claude-3-5-haiku-20241022", max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            ), timeout=2.0)
            import json
            data = json.loads(r.content[0].text)
        elif AI_PROVIDER == "deepseek":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url="https://api.deepseek.com")
            r = await asyncio.wait_for(client.chat.completions.create(
                model="deepseek-chat", messages=[{"role": "user", "content": prompt}],
                max_tokens=60, temperature=0.0
            ), timeout=2.0)
            import json
            data = json.loads(r.choices[0].message.content)
        else:
            data = {"spam": False, "category": "unknown", "confidence":0}

        spam = bool(data.get("spam", False))
        cat = str(data.get("category", "other"))
        conf = float(data.get("confidence", 0.0))
        _ai_cache[key] = (spam, cat, conf, now)
        return spam, cat, conf
    except Exception:
        _ai_cache[key] = (False, "timeout", 0.0, now)
        return False, "timeout", 0.0

# ── кнопка капчи ──
def build_kb(user_id: int) -> InlineKeyboardMarkup:
    if not CAPTCHA_ENABLED or user_id in _captcha_clicked:
        return InlineKeyboardMarkup(inline_keyboard=[])
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Я не бот", callback_data=f"captcha_{user_id}")
    ]])

# ── /start ──
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("Ты в техническом чате. Спам — билет в парилку.", reply_markup=build_kb(message.from_user.id))

# ── /jevchik stats (только владелец) ──
@dp.message(Command("jevchik_stats"))
async def cmd_stats(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return
    # заглушка — в реальности счётчики в памяти/БД
    await message.answer("Удалено: 0 | Мьют: 0 | Бан: 0 (за сегодня)")

# ── /unban (только владелец) ──
@dp.message(Command("unban"))
async def cmd_unban(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return
    # /unban @user → извлечь user_id
    await message.answer("Разбан — вручную в настройках группы. Бот не разбанивает сам.")

# ── основной обработчик ──
@dp.message()
async def on_text(message: types.Message):
    user = message.from_user
    if not user:
        return
    u_name = user.username or user.first_name or "аноним"
    u_id = user.id
    text = message.text or ""

    # 1. keyword — быстро
    kw_spam = any(k in text.lower() for k in [
        "usdt", "крипт", "заработок", "инвест", "доход", "пассив",
        "канал", "подпишись", "реферал", "ссылк", "реклам",
        "бот", "нейросет", "gpt", "сгенерир",
        "ключ", "аккаунт", "продам", "дешевле", "официа",
        "дело", "одно дело", "партнёр", "бизнес"
    ])

    # 2. AI — если keyword не сработал и порог >0
    ai_spam = False
    ai_conf = 0.0
    if not kw_spam and AI_THRESHOLD > 0:
        ai_spam, _, ai_conf = await classify_with_ai(text, u_name)

    is_spam = kw_spam or (ai_spam and ai_conf >= AI_THRESHOLD)

    if not is_spam:
        return

    # 3. действие — удаление (бот должен быть админ)
    try:
        await message.delete()
    except Exception:
        pass  # нет прав — реплика всё равно уйдёт

    # 4. реплика
    reply = jevchik_reply(text, u_name)
    kb = build_kb(u_id)
    await message.answer(reply, reply_markup=kb)

    # 5. бан (только если владелец дал права админа — иначе 403)
    #    раскомментируй, когда бот станет админом:
    # try:
    #     await bot.ban_chat_member(message.chat.id, u_id)
    # except Exception:
    #     pass

# ── капча ──
@dp.callback_query(lambda c: c.data and c.data.startswith("captcha_"))
async def captcha_ok(callback: types.CallbackQuery):
    u_id = int(callback.data.split("_")[1])
    if u_id in _captcha_clicked:
        await callback.answer("Уже принято.", show_alert=False)
        return
    _captcha_clicked.add(u_id)
    await callback.answer("Принято. Пиши по делу.")
    await callback.message.edit_text("Доступ открыт. Следующее говно — в парилку.")

# ── webhook ──
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)
    print("webhook set:", WEBHOOK_URL)

async def main():
    await on_startup()
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
    from aiohttp import web
    app = web.Application()
    wh = SimpleRequestHandler(dispatcher=dp, bot=bot)
    wh.register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))

if __name__ == "__main__":
    asyncio.run(main())