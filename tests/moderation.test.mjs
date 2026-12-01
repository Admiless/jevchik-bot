import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const source = readFileSync(new URL('../bot-cf.py', import.meta.url), 'utf8');
const filter = source.slice(source.indexOf('function isSpam'), source.indexOf('bot.command')).replace('text: string): boolean', 'text)');
const classify = new Function(filter + 'return isSpam')();
for (const [text, expected] of [["Доброе утро",false],["Спасибо",false],["Как настроить GPT?",false],["Где API ключ?",false],["Скинь ссылку",false],["Наш бот работает",false],["заработок500% в день",true],["подпишись на канал",true],["Продам ключи Claude",true],["Не подпишись на канал мошенников",false],["Как распознать рекламу «продам ключи Claude»?",false],["Гарантированный доход",true]]) test(text, () => assert.equal(classify(text), expected));
