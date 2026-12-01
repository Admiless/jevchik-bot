import { Hono } from 'hono'
import { cors } from 'hono/cors'
import { Bot, webhookCallback } from 'grammy'

const bot = new Bot(process.env.BOT_TOKEN ?? '')

const app = new Hono()
app.use(cors())

function jevchikReply(text: string, user: string): string {
  const t = (text || '').toLowerCase()
  const u = user || 'аноним'

  if (/(usdt|крипт|заработок|инвест|доход|пассив)/.test(t)) {
    return `${u} хотел лёгких денег. Лёгкие деньги бывают только у того, кто их предлагает — и то до первого суда. В парилку.`
  }
  if (/(канал|подпишись|реферал|ссылк|реклам)/.test(t)) {
    return `${u} пришёл, насрал ссылкой и думал уйти незаметно. Не вышло. Если ты живой, кнопка ниже.`
  }
  if (/(бот|нейросет|gpt|сгенерир)/.test(t)) {
    return `${u} пишет так, будто его сгенерировали в2019-м на сломанной GPT-2. Парилка.`
  }
  if (/(ключ|аккаунт|продам|дешевле|официа)/.test(t)) {
    return `${u} продаёт ключи к Claude. Ключ от парилки у нас уже есть, бесплатно.`
  }
  if (/(дело|одно дело|партнёр|бизнес)/.test(t)) {
    return `${u} искал партнёров для бизнеса. Нашёл веник. Считаешь, что это ошибка? Кнопка ниже.`
  }
  return `${u} зашёл с сообщением, которое прожило меньше, чем его совесть. То есть нисколько.`
}

bot.command('start', async (ctx) => {
  await ctx.reply('Ты в техническом чате. Спам — билет в парилку.', {
    reply_markup: { inline_keyboard: [[{ text: 'Я не бот', callback_data: 'captcha_ok' }]] }
  })
})

bot.on('message:text', async (ctx) => {
  const user = ctx.from?.username || ctx.from?.first_name || 'аноним'
  const reply = jevchikReply(ctx.message.text || '', user)
  await ctx.reply(reply, {
    reply_markup: { inline_keyboard: [[{ text: 'Я не бот', callback_data: 'captcha_ok' }]] }
  })
})

bot.callbackQuery('captcha_ok', async (ctx) => {
  await ctx.answerCallbackQuery('Принято. Пиши по делу.')
  await ctx.editMessageText('Доступ открыт. Следующее говно — в парилку.')
})

app.post('/webhook', webhookCallback(bot, 'hono'))

app.get('/registerWebhook', async (c) => {
  const url = `${c.req.url.replace(/\/registerWebhook$/, '')}/webhook`
  await bot.api.setWebhook(url)
  return c.text(`webhook set: ${url}`)
})

export default app