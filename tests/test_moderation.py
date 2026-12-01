import ast
import pathlib
import re
import unicodedata
import unittest

source = pathlib.Path(__file__).resolve().parents[1] / "bot.py"
tree = ast.parse(source.read_text(encoding="utf-8"))
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "is_spam")
ns = {"re": re, "unicodedata": unicodedata}
exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), "exec"), ns)

class SpamTests(unittest.TestCase):
    def test_cases(self):
        for text, expected in [["Доброе утро",False],["Спасибо",False],["Как настроить GPT?",False],["Где API ключ?",False],["Скинь ссылку",False],["Наш бот работает",False],["заработок500% в день",True],["подпишись на канал",True],["Продам ключи Claude",True],["Не подпишись на канал мошенников",False],["Как распознать рекламу «продам ключи Claude»?",False],["Гарантированный доход",True]]:
            with self.subTest(text=text):
                self.assertEqual(ns["is_spam"](text), expected)
