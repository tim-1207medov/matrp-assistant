# -*- coding: utf-8 -*-
"""
МАТРЕШКА АССИСТЕНТ — Telegram-бот по правилам Matreshka RP.
Источник правил: forum.matrp.ru и support.matrp.ru (база kb_data.json).

Запуск:
    pip install -r requirements.txt
    TOKEN=ВАШ_ТОКЕН_БОТА python bot.py

Опционально (умные ответы на любые формулировки):
    GEMINI_API_KEY=ключ GEMINI_MODEL=gemini-2.0-flash TOKEN=... python bot.py
    Ключ берётся бесплатно на https://aistudio.google.com/apikey
"""

import json
import os
import re
import time
import urllib.request
import urllib.parse

import telebot
from telebot import types

# ---------------- НАСТРОЙКИ ----------------

TOKEN = os.environ.get("TOKEN", "").strip()
if not TOKEN:
    _tok_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot_token.txt")
    if os.path.exists(_tok_file):
        TOKEN = open(_tok_file, encoding="utf-8").read().strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb_data.json")
MAX_MESSAGE_LEN = 3800

# Основные разделы меню (в порядке показа)
MAIN_CATEGORIES = [
    ("server_rules", "📜 Общие правила серверов"),
    ("gov_rules", "🏛 Правила для гос. организаций"),
    ("opg_rules", "🥊 Правила для ОПГ"),
    ("admin_rules", "👮 Правила для администрации"),
    ("complaints", "📩 Правила подачи жалоб"),
]
EXTRA_CATEGORIES = [
    ("factions", "🎖 Фракции"),
    ("underworld", "🌃 Криминал"),
    ("jail", "🔒 Тюрьма"),
    ("game_basics", "🎮 Основы игры"),
    ("0-start-and-interaction", "🚀 Начало игры"),
    ("preparing_for_the_game", "📦 Подготовка к игре"),
    ("events", "🎪 Мероприятия"),
    ("family", "👨‍👩‍👧 Семьи"),
    ("weapon", "🔫 Оружие"),
    ("transport", "🚗 Транспорт"),
    ("realty", "🏠 Недвижимость"),
    ("businesses", "🏪 Бизнесы"),
    ("regular_jobs", "💼 Обычные работы"),
    ("government_works", "🏗 Гос. работы"),
    ("public_places", "🏙 Общественные места"),
    ("sto", "🔧 СТО"),
    ("donations", "💎 Донат"),
    ("character_appearance", "✂️ Внешность персонажа"),
    ("music", "🎧 Музыка"),
]

# Жаргон и синонимы для поиска
SYNONYMS = {
    "дм": "дм deathmatch убийство без причины",
    "дб": "дб deathmatch наезд",
    "снк": "снк самоубийство",
    "ск": "ск самоповреждение самоубийство",
    "капт": "капт захват территория война",
    "капте": "капт захват территория война",
    "каптить": "капт захват территория",
    "каптов": "капт захват территория",
    "чс": "чёрный список чс",
    "rep": "репорт жалоба",
    "рп": "роль отыгровка",
    "rp": "роль отыгровка",
    "аim": "аим прицел",
    "афк": "афк отключение",
    "твинк": "твинк мультиаккаунт второй аккаунт",
    "чит": "читы стороннее по читы",
    "читы": "читы стороннее по",
    "баг": "баг багоюз",
    "багаюз": "багоюз баг",
    "вирты": "вирт вирты игровая валюта деньги",
    "вирт": "вирт вирты игровая валюта",
    "лидерка": "лидер",
    "опг": "опг криминальная организация банда гетто",
    "гетто": "гетто опг территория",
    "перевод": "перевод переход",
    "жалоба": "жалоба обжалование",
    "обжаловать": "обжалование жалоба наказание",
    "бан": "блокировка бан",
    "мут": "мут блокировка чата",
    "стрелка": "стрела стрела",
    "материал": "материалы доставка",
    "промо": "промокод",
    "админа": "администратор администрация жалоба",
    "админов": "администратор администрация",
    "админ": "администратор администрация",
    "залоб": "жалоба обжалование",
    "лайдер": "лидер",
    "лидера": "лидер",
    "лидере": "лидер",
    "каптся": "капт захват территория",
}

STOPWORDS = {
    "какой", "какая", "какие", "как", "что", "где", "когда", "почему", "зачем",
    "можно", "нельзя", "если", "я", "мы", "ты", "вы", "он", "она", "они", "это",
    "и", "в", "на", "с", "по", "за", "от", "до", "из", "у", "о", "а", "но", "то",
    "есть", "быть", "был", "была", "будет", "хочу", "мне", "меня", "тебе", "тебя",
    "скажи", "расскажи", "ответь", "пожалуйста", "правило", "правила", "правил",
    "правилох", "матрешка", "матрёшка", "matreshka", "rp", "рп", "сервер", "сервера",
    "сервере", "бот", "помощь", "привет", "спасибо", "ли",
}

# Русские окончания для лёгкого стемминга
ENDINGS = [
    "иями", "ями", "ами", "ов", "ев", "ей", "ий", "ый", "ая", "яя", "ое", "ее",
    "ые", "ие", "ую", "юю", "ом", "ем", "ам", "ям", "ах", "ях", "ть", "ла", "ло",
    "ли", "ешь", "ишь", "ую", "ет", "ит", "ут", "ют", "ат", "ят", "ся", "сь",
]


def normalize(text):
    text = text.lower().replace("ё", "е")
    return re.sub(r"[^a-zа-я0-9 /]+", " ", text)


def stem(word):
    for end in ENDINGS:
        if len(word) > len(end) + 3 and word.endswith(end):
            return word[: -len(end)]
    return word


def tokenize(text):
    tokens = []
    for w in normalize(text).split():
        if not w or w in STOPWORDS:
            continue
        tokens.append(stem(w) if len(w) > 4 else w)
    return tokens


def query_tokens(raw):
    raw = " " + raw + " "
    expanded = raw
    for slang, full in SYNONYMS.items():
        if re.search(r"[^а-яa-z]" + slang + r"[^а-яa-z]", raw):
            expanded += " " + full
    return tokenize(expanded)


# ---------------- БАЗА ЗНАНИЙ ----------------

class KnowledgeBase:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.docs = json.load(f)
        self.chunks = []
        for di, d in enumerate(self.docs):
            self.chunks.extend(self._split_doc(di, d))
        # словарь для idf
        df = {}
        for c in self.chunks:
            for t in set(c["tokens"]):
                df[t] = df.get(t, 0) + 1
        n = max(1, len(self.chunks))
        self.idf = {t: 1.0 + 2.5 * (n - cnt + 0.5) / (cnt + 0.5) for t, cnt in df.items()}
        self.by_cat = {}
        for di, d in enumerate(self.docs):
            self.by_cat.setdefault(d["category"], []).append(di)

    @staticmethod
    def _split_doc(di, doc):
        """Режет статью на смысловые блоки по нумерованным пунктам."""
        raw_lines = [ln.strip() for ln in doc["text"].split("\n") if ln.strip()]
        numbered = re.compile(r"^\d+(\.\d+)*\.?\s|^\d+\.\s|^Примечание|^Исключение|^Пояснение|^Пример")
        chunks, buf = [], []
        for line in raw_lines:
            if buf and len(" ".join(buf)) > 480 and numbered.match(line):
                chunks.append(" ".join(buf))
                buf = [line]
            else:
                buf.append(line)
        if buf:
            chunks.append(" ".join(buf))
        out = []
        for ch in chunks:
            if len(ch) < 25:
                continue
            out.append({
                "doc_index": di,
                "category": doc["category"],
                "category_title": doc["category_title"],
                "title": doc["title"],
                "url": doc["url"],
                "text": ch,
                "tokens": tokenize(ch[:1500]),
            })
        return out

    def search(self, query, top_k=4):
        qt = query_tokens(query)
        if not qt:
            return []
        scored = []
        for c in self.chunks:
            score = 0.0
            hit = 0
            for t in qt:
                if t in c["tokens"]:
                    hit += 1
                    score += self.idf.get(t, 1.0)
            if not hit:
                continue
            cover = hit / len(qt)
            # фраза целиком — сильный бонус
            if normalize(query)[:60] in normalize(c["text"]):
                score *= 1.6
            # совпадение с названием статьи
            title_tokens = tokenize(c["title"])
            if title_tokens and sum(1 for t in qt if t in title_tokens) / max(1, len(qt)) > 0.34:
                score *= 1.8
            score *= 1 + 0.25 * cover
            # штраф за длинные фрагменты — короткие точные пункты ценнее
            score /= 1.0 + len(c["text"]) / 700.0
            scored.append((score, c))
        scored.sort(key=lambda x: -x[0])
        results = []
        per_doc = {}
        for score, c in scored:
            # не более двух фрагментов с одной статьи
            if per_doc.get(c["doc_index"], 0) >= 2:
                continue
            per_doc[c["doc_index"]] = per_doc.get(c["doc_index"], 0) + 1
            results.append({"score": score, "chunk": c})
            if len(results) >= top_k:
                break
        return results
    def top_context(self, query, k=6):
        parts = []
        for r in self.search(query, top_k=k + 2):
            c = r["chunk"]
            parts.append(f"[{c['category_title']} — {c['title']}]\n{c['text']}")
            if len(parts) >= k:
                break
        return "\n\n".join(parts)


KB = KnowledgeBase(DATA_FILE)

# ---------------- GEMINI (опционально) ----------------

GEMINI_SYS = (
    "Ты — «Матрешка Ассистент», помощник по правилам игрового проекта Matreshka RP. "
    "Отвечай ТОЛЬКО на основе приведённого контекста с правилами. "
    "Указывай номера пунктов правил (например «согласно п. 3.7»). "
    "Если в контексте нет ответа, так и скажи и посоветуй задать вопрос администрацию через /rep или на forum.matrp.ru. "
    "Если вопрос вообще не про Матрешку РП и её правила — вежливо объясни, что ты про правила проекта. "
    "Отвечай кратко, по-русски, без воды."
)


def ask_gemini(question, context_text):
    prompt = GEMINI_SYS + "\n\nКОНТЕКСТ ПРАВИЛ:\n" + context_text[:12000] + "\n\nВОПРОС:\n" + question
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + GEMINI_MODEL
        + ":generateContent?key=" + GEMINI_API_KEY
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


# ---------------- TELEGRAM ----------------

bot = telebot.TeleBot(TOKEN) if TOKEN else None

WELCOME = (
    "🪆 Привет! Я Матрешка Ассистент — отвечаю на вопросы по правилам Matreshka RP.\n\n"
    "Я знаю:\n"
    "• общие правила серверов\n"
    "• правила для гос. организаций\n"
    "• правила для ОПГ\n"
    "• правила администрации\n"
    "• правила подачи жалоб\n"
    "• и много всего остального про игру\n\n"
    "Просто напиши свой вопрос текстом — например: «что будет за обман игрока» или «как подать жалобу». "
    "Или выбери раздел в меню 👇"
)


def main_menu_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    for key, label in MAIN_CATEGORIES:
        kb.add(types.InlineKeyboardButton(label, callback_data=f"cat:{key}"))
    kb.add(types.InlineKeyboardButton("📚 Другие разделы", callback_data="more_cats"))
    kb.add(types.InlineKeyboardButton("❓ Как задать вопрос", callback_data="howto"))
    return kb


def cat_keyboard(cat_key):
    kb = types.InlineKeyboardMarkup(row_width=2)
    docs = KB.by_cat.get(cat_key, [])
    for di in docs:
        d = KB.docs[di]
        kb.add(types.InlineKeyboardButton(clip(d["title"], 58), callback_data=f"art:{di}"))
    kb.add(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
    return kb


def clip(text, n):
    return text if len(text) <= n else text[: n - 1] + "…"


@bot.message_handler(commands=["start", "help"])
def cmd_start(message):
    bot.send_message(message.chat.id, WELCOME, reply_markup=main_menu_keyboard())


@bot.callback_query_handler(func=lambda c: True)
def on_callback(call):
    data = call.data
    try:
        if data == "menu":
            bot.edit_message_text(WELCOME, call.message.chat.id, call.message.message_id,
                                  reply_markup=main_menu_keyboard())
        elif data == "howto":
            bot.edit_message_text(
                "Напиши вопрос обычным текстом, любыми словами:\n"
                "• «что за чс если продавать вирты»\n"
                "• «наказание за дм»\n"
                "• «как каптить территорию»\n"
                "• «хочу обжаловать бан»\n\n"
                "Я найду подходящие пункты правил и покажу источник. Если ответ не найдётся — "
                "смотри разделы в меню или пиши в репорт: /rep.",
                call.message.chat.id, call.message.message_id, reply_markup=main_menu_keyboard())
        elif data == "more_cats":
            kb = types.InlineKeyboardMarkup(row_width=2)
            for key, label in EXTRA_CATEGORIES:
                kb.add(types.InlineKeyboardButton(label, callback_data=f"cat:{key}"))
            kb.add(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
            bot.edit_message_text("Другие разделы базы знаний:", call.message.chat.id,
                                  call.message.message_id, reply_markup=kb)
        elif data.startswith("cat:"):
            cat_key = data[4:]
            docs = KB.by_cat.get(cat_key, [])
            label = dict(MAIN_CATEGORIES + EXTRA_CATEGORIES).get(cat_key, cat_key)
            if not docs:
                bot.edit_message_text("В этом разделе пока нет статей.", call.message.chat.id,
                                      call.message.message_id, reply_markup=main_menu_keyboard())
                return
            bot.edit_message_text(f"Раздел «{label}». Выбери тему:", call.message.chat.id,
                                  call.message.message_id, reply_markup=cat_keyboard(cat_key))
        elif data.startswith("art:"):
            di = int(data[4:])
            send_doc(call.message.chat.id, di)
            bot.answer_callback_query(call.id)
            return
        bot.answer_callback_query(call.id)
    except Exception:
        try:
            bot.answer_callback_query(call.id)
        except Exception:
            pass


def send_doc(chat_id, di):
    d = KB.docs[di]
    text = f"📖 {d['category_title']} — {d['title']}\n\n{d['text']}\n\nИсточник: {d['url']}"
    for i in range(0, len(text), MAX_MESSAGE_LEN):
        bot.send_message(chat_id, text[i:i + MAX_MESSAGE_LEN],
                         disable_web_page_preview=True)


# ---------------- ОТВЕТ НА ВОПРОС ----------------

def format_results(results, max_results=3):
    if not results:
        return None
    best = results[0]["score"]
    blocks = []
    shown_titles = set()
    for r in results:
        c = r["chunk"]
        if r["score"] < best * 0.28:
            continue
        if c["title"] in shown_titles and len(blocks) >= 2:
            continue
        shown_titles.add(c["title"])
        blocks.append(
            f"🔹 {c['category_title']} — {c['title']}\n"
            f"{c['text'][:1400]}\n"
            f"Источник: {c['url']}"
        )
        if len(blocks) >= max_results:
            break
    if not blocks:
        return None
    return "\n\n———\n\n".join(blocks)


@bot.message_handler(content_types=["text"])
def on_text(message):
    q = message.text.strip()
    if not q:
        return
    results = KB.search(q)

    if GEMINI_API_KEY:
        try:
            context = KB.top_context(q)
            answer = ask_gemini(q, context)
            kb_btn = types.InlineKeyboardMarkup()
            kb_btn.add(types.InlineKeyboardButton("📚 Открыть меню разделов", callback_data="menu"))
            bot.send_message(message.chat.id, answer, reply_markup=kb_btn,
                             disable_web_page_preview=True)
            return
        except Exception as e:
            print("Gemini error:", repr(e))

    answer = format_results(results)
    if answer:
        kb_btn = types.InlineKeyboardMarkup()
        kb_btn.add(types.InlineKeyboardButton("📚 Открыть меню разделов", callback_data="menu"))
        header = "Вот что я нашла по правилам:\n\n"
        for i in range(0, len(header + answer), MAX_MESSAGE_LEN):
            bot.send_message(message.chat.id, (header + answer)[i:i + MAX_MESSAGE_LEN],
                             reply_markup=kb_btn if i + MAX_MESSAGE_LEN >= len(header + answer) else None,
                             disable_web_page_preview=True)
    else:
        bot.send_message(
            message.chat.id,
            "Не нашла подходящих пунктов 🤔\n\nПопробуй переформулировать или выбери раздел в меню. "
            "Сложные случаи (споры с администрацией, апелляции) решаются через репорт /rep в игре "
            "или на форуме: https://forum.matrp.ru",
            reply_markup=main_menu_keyboard(),
        )


def main():
    if not TOKEN:
        print("ОШИБКА: токен не найден.")
        print("Создай файл bot_token.txt рядом с bot.py и вставь в него токен из @BotFather.")
        raise SystemExit(1)
    print(f"Матрешка Ассистент запущена. Статей в базе: {len(KB.docs)}")
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=25)
        except Exception as e:
            print("Перезапуск polling после ошибки:", repr(e))
            time.sleep(5)


if __name__ == "__main__":
    main()
