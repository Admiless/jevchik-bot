import { Hono } from 'hono'
import { Bot, webhookCallback } from 'grammy'

const bot = new Bot(process.env.BOT_TOKEN ?? '')

const app = new Hono()

function isSpam(text: string): boolean {
  const t = text.normalize('NFKC').toLowerCase().replace(/[\u200b-\u200d\ufeff]/g, '').replace(/\s+/g, ' ').trim()
  if (/^(?:не\s+(?:подпишись|подписывайтесь|вступай|переходи)|как\s+(?:распознать|отличить|проверить))(?=\s|$)/u.test(t.replace(/$/,' '))) return false
  return /(?:гарантированн\w*|без риска|без вложений|500\s*%).{0,80}(?:доход|заработ|прибыл)|(?:доход|заработ|прибыл).{0,80}(?:без риска|без вложений|500\s*%)/u.test(t)
    || /(?:подпишись|подписывайтесь|вступай|переходи).{0,60}(?:канал|t\.me\/)/u.test(t)
    || /(?:продам|продаю).{0,50}(?:ключи|аккаунты).{0,50}(?:claude|gpt|chatgpt)/u.test(t)
}

function jevchikReply(text: string): string {
  const t = text.normalize('NFKC').toLowerCase()
  if (/(продам|продаю).{0,50}(ключи|аккаунты)/u.test(t)) return "Ключи продаёшь? Ключ от парилки у нас бесплатный."
  if (/(подпишись|подписывайтесь|вступай|переходи)/u.test(t)) return "Рекламой насрал, а веник забыл. В парилку."
  return "Лёгкие деньги? Пиздёж с процентами. В парилку."
}

bot.command('start', async (ctx) => {
  if (ctx.chat.type === 'private') await ctx.reply('Антиспам для технического чата.')
})

bot.on('message:text', async (ctx) => {
  if (!ctx.from || ctx.from.is_bot || ctx.message.sender_chat) return
  if (!['group', 'supergroup'].includes(ctx.chat.type)) return
  if (ctx.message.text.startsWith('/') || !isSpam(ctx.message.text)) return
  await ctx.reply(jevchikReply(ctx.message.text))
})

bot.callbackQuery('captcha_ok', async (ctx) => {
  await ctx.answerCallbackQuery({ text: 'Эта кнопка устарела.', show_alert: true })
})

app.post('/webhook', async (c, next) => {
  const secret = process.env.WEBHOOK_SECRET
  if (!secret || c.req.header('X-Telegram-Bot-Api-Secret-Token') !== secret) {
    return c.text('Forbidden', 403)
  }
  await next()
}, webhookCallback(bot, 'hono'))

export default app
