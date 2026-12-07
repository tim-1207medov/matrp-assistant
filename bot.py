# -*- coding: utf-8 -*-
"""
МАТРЕШКА АССИСТЕНТ — Telegram-бот по правилам Matreshka RP.
Источник правил: forum.matrp.ru и support.matrp.ru (база kb_data.json).

Запуск:
    pip install -r requirements.txt
    TOKEN=ВАШ_ТОКЕН_БОТА python bot.py

Опционально (умные ответы на любые формулировки):
    GEMINI_API_KEY=ключ GEMINI_MODEL=gemini-2.0-flash TOKEN=... python bot.py
"""

import json
import os
import math
import re
import time
import urllib.request
import urllib.parse

import telebot
from telebot import types

try:
    import monitor
except Exception:  # модуль отсутствует — бот работает без слётов
    monitor = None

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

# Основные разделы меню (в порядке показа): главное меню — компактное
MAIN_CATEGORIES = [
    ("server_rules", "📜 Общие правила серверов"),
]
# Разделы, собранные в хаб под кнопкой «Общие правила серверов»
RULES_HUB_ITEMS = [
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
    ("for_newbies", "🌱 Для новичков"),
    ("ready_info", "ℹ️ Готовая информация"),
    ("org_guides", "🧩 Механика организаций"),
    ("unofficial_orgs", "🎭 Неофициальные организации"),
    ("character_appearance", "✂️ Внешность персонажа"),
    ("music", "🎧 Музыка"),
]
ALL_CATEGORIES = MAIN_CATEGORIES + RULES_HUB_ITEMS + EXTRA_CATEGORIES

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
    "aim": "аим прицел",
    "афк": "афк отключение",
    "твинк": "твинк мультиаккаунт второй аккаунт",
    "чит": "читы стороннее по читы",
    "читы": "читы стороннее по",
    "баг": "баг багоюз",
    "багаюз": "багоюз баг",
    "вирты": "вирт вирты игровая валюта деньги",
    "вирт": "вирт вирты игровая валюта",
    "лидерка": "лидер",
    "опг": "опг криминал банда гетто",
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
    "мг": "мг метагейминг",
    "пг": "пг пауэргейминг",
    "тк": "тк тимкилл",
    "рк": "рк ревенжкилл",
    "гм": "гм годмод",
    "оос": "оос",
    "ик": "ик инчар",
    "нрп": "нрп нонрп",
    "зз": "зз зелёная зона",
    "бх": "бх банихоп",
    "сх": "сх спидхак",
    "тдм": "тдм тдм",
    "мдм": "мдм мдм",
    "нонрп": "нонрп нрп вне роли",
    "метагейминг": "метагейминг мг",
    "пауэргейминг": "пауэргейминг пг",
    "деморган": "деморган тюрьма кпз",
    "кпз": "кпз тюрьма деморган",
    "donat": "донат матрешкоины премиум магазин",
    "ранг": "ранг повышение повышение через форум",
    "повышение": "повышение ранг",
    "повыситься": "повышение ранг",
    "вступить": "вступить фракция организация полиция армия больница",
    "вступление": "вступление фракция организация",
    "ук": "ук уголовный кодекс",
    "коап": "коап административный кодекс",
}
SYNONYMS.update({
    "оспорить": "оспорить обжалование наказание жалоба",
    "донат": "донат матрешкоины премиум",
    "коины": "коины матрешкоины донат",
    "машина": "машина транспорт автомобиль",
    "машину": "машина транспорт автомобиль",
    "авто": "авто транспорт автомобиль",
    "автомобиль": "автомобиль транспорт машина",
    "купить": "купить покупка приобретение",
    "куплю": "купить покупка приобретение",
    "жениться": "жениться свадьба семья",
    "свадьба": "свадьба семья женитьба",
    "зарплата": "зарплата оплата заработок",
    "заработок": "заработок деньги вирты работа",
    "виртов": "вирты вирт вирты игровая валюта",
    "скока": "сколько",
    "када": "когда",
    "скилы": "скиллы",
    "скилл": "скиллы",
    "скиллов": "скиллы",
    "качаться": "качаться прокачка уровень",
    "прокачка": "прокачка уровень навык",
    "ачивка": "ачивка достижение",
    "мат": "мат оскорбление нецензурный",
    "материться": "мат оскорбление нецензурный",
    "мате": "мат оскорбление нецензурный",
    "хелпер": "хелпер стажер администрация",
    "хелперы": "хелпер стажер администрация",
    "стажер": "стажер хелпер администрация",
    "навигатор": "навигатор навигацион gps карта",
    "облик": "облик скин внешность",
    "скин": "скин облик внешность",
    "чертеж": "чертеж износ транспорт ремонт",
    "аукцион": "аукцион торги ставка",
    "мороз": "мороз заморозка опг приостановка",
    "вербовка": "вербовка собеседование набор",
    "овераунд": "овераунд овераунд",
    "игре": "игре игра игровые игров",
    "термин": "термин терминология глоссарий словарь",
    "глоссарий": "термин терминология",
    "руководитель": "руководитель руководство начальство директор",
    "руководству": "руководитель руководство начальство",
    "руководительницу": "руководитель руководство начальство",
    "начальник": "начальник руководство начальство",
    "начальство": "начальник руководство начальство",
    "подразделение": "подразделение отделение отряд",
    "подразделений": "подразделение отделение отряд",
})

STOPWORDS = {
    "какой", "какая", "какие", "как", "что", "где", "когда", "почему", "зачем",
    "можно", "нельзя", "если", "я", "мы", "ты", "вы", "он", "она", "они", "это",
    "и", "в", "на", "с", "по", "за", "от", "до", "из", "у", "о", "а", "но", "то",
    "есть", "быть", "был", "была", "будет", "хочу", "мне", "меня", "тебе", "тебя",
    "скажи", "расскажи", "ответь", "пожалуйста", "правило", "правила", "правил",
    "купить", "куплю", "покупка", "покупке", "покупаю", "приобретение", "приобрести",
    "продать", "продаю", "арендовать", "аренда", "заработать", "устроиться",
    "правилох", "матрешка", "матрёшка", "matreshka", "rp", "рп", "сервер", "сервера",
    "сервере", "бот", "помощь", "привет", "спасибо", "ли",
    "сколько", "стоит", "стоить", "такое", "такой", "такая", "таков",
    "означает", "значит", "объясни", "объясните", "подскажи", "подскажите",
    "скажите", "интересует", "кто", "нужно", "надо", "цена",
    "пункт", "пунктов", "пункте", "пункты", "статья", "статьи", "статье",
    "статье", "статью", "статье",
}

# ---------------- ГЛОССАРИЙ RP-ТЕРМИНОВ ----------------
# Определения из официальной статьи «RP-термины, отыгровки и команды» (support.matrp.ru).

GLOSSARY = {
    "дм": ("DM", "Deathmatch", "Убийство без причины."),
    "дб": ("DB", "DriveBy", "Убийство с машины (или машиной)."),
    "ск": ("SK", "Spawn Kill", "Убийство при появлении персонажа."),
    "тк": ("TK", "TeamKill", "Убийство своих союзников."),
    "рп": ("RP", "RolePlay", "Игра по ролям, где каждый игрок должен соблюдать свою роль."),
    "мг": ("MG", "MetaGaming",
           "Использование информации, полученной вне игры (из реального мира), "
           "в игровом процессе (например, из чатов ООС)."),
    "гм": ("GM", "GodMode", "Неуязвимость персонажа."),
    "пг": ("PG", "PowerGaming",
           "Изображение себя как героя: например, когда у тебя нет оружия, но ты идёшь "
           "на вооружённого противника, или когда пять человек нападают на одного."),
    "рк": ("RK", "RevengeKill",
           "Возвращение на место, где тебя убили; убийство с целью мести; "
           "неоднократное убийство одного и того же игрока."),
    "бх": ("BH", "BunnyHop", "Нон-РП бег с прыжками, который используется для ускорения передвижения."),
    "зз": ("ЗЗ", "Зелёная зона",
           "Общественные места, где запрещено совершать агрессивные действия: "
           "например, площади у мэрии, вокзалы, больницы."),
    "фр": ("FR", "FastReloading", "Баг с быстрой перезарядкой."),
    "фм": ("FM", "FastMoving", "Баг с быстрым перемещением."),
    "сх": ("SH", "SpeedHack", "Спидхак — чит на быстрое перемещение."),
    "фф": ("FF", "FriendlyFire",
           "Стрельба по своим союзникам без намерения разобраться, а с целью причинить минимальный урон."),
    "цк": ("CK", "CharacterKill", "Убийство персонажа по РП — запрещено на сервере."),
    "урп": ("URP", "UnRolePlay", "Уход от РП — действия, которые не соответствуют роли персонажа."),
    "нрп": ("NRP", "NonRP", "Уход от РП — поведение, не соответствующее роли персонажа."),
    "орп": ("ORP", "OffRolePlay", "Уход от РП."),
    "тдм": ("TDM", "Team DeathMatch", "Массированное убийство на основе команд."),
    "мдм": ("MDM", "Mass DeathMatch", "Массовое убийство без причины."),
    "пк": ("PK", "PlayerKill", "Убийство другого игрока, соответствующее РП."),
    "фцк": ("FCK", "Faction Character Kill", "Убийство персонажа по фракционным мотивам."),
    "оос": ("OOC", "Out of Character",
            "Вне роли персонажа: информация и действия, никак не касающиеся игры на RP-проекте. "
            "OOC-чат — сообщения, напрямую не касающиеся игрового мира."),
    "ик": ("IC", "In Character",
           "В роли персонажа: внутриигровая информация и действия. "
           "IC-чат — обмен внутриигровой информацией."),
    "аим": ("AIM", "Aimbot", "Читы, связанные с автоматическим наведением на игрока."),
    "афк": ("AFK", "Away From Keyboard", "Отход от компьютера/клавиатуры; персонаж бездействует."),
    "кпз": ("КПЗ", "Камера предварительного заключения",
            "Тюрьма (деморган): место, куда помещают игроков за нарушение законов сервера "
            "или правил. Досрочный выход — через адвоката или после отбытия срока."),
    "деморган": ("Деморган", "КПЗ",
                 "Помещение игрока в КПЗ (тюрьму) за нарушение правил; срок назначает администратор."),
    "вирт": ("Вирты", "игровая валюта",
             "Игровые деньги проекта. Покупка виртов у посторонних за реальные деньги "
             "связана с риском блокировки — смотри правила."),
}

# латинские написания → кириллические аббревиатуры (MG и МГ для поиска — разные слова!)
LAT2CYR = {
    "mg": "мг", "dm": "дм", "aim": "аим", "aimbot": "аим", "pg": "пг", "tk": "тк", "rk": "рк", "gm": "гм",
    "sk": "ск", "db": "дб", "bh": "бх", "sh": "сх", "ff": "фф", "ck": "цк",
    "urp": "урп", "nrp": "нрп", "orp": "орп", "tdm": "тдм", "mdm": "мдм",
    "pk": "пк", "fck": "фцк", "ooc": "оос", "ic": "ик", "fr": "фр", "fm": "фм",
    "metagaming": "мг", "powergaming": "пг", "deathmatch": "дм", "godmode": "гм",
    "revengekill": "рк", "spawnkill": "ск", "teamkill": "тк", "bunnyhop": "бх",
    "speedhack": "сх", "nonrp": "нрп", "fastreloading": "фр", "fastmoving": "фм",
    "friendlyfire": "фф", "characterkill": "цк", "playerkill": "пк",
}

# как полное название → аббревиатура глоссария
FULL2ABBR = {
    "метагейминг": "мг", "пауэргейминг": "пг", "тимкилл": "тк",
    "deathmatch": "дм", "годмод": "гм", "ревенжкилл": "рк",
    "нонрп": "нрп", "инчар": "ик", "банихоп": "бх", "спидхак": "сх",
    "рольплей": "рп",
}

ABBR_TOKENS = set(GLOSSARY) | set(FULL2ABBR) | set(SYNONYMS)

PUNISH_INTENT_RE = re.compile(
    r"что\s+будет|наказан|какое\s+наказание|штраф|\bбан\b|\bwarn\b|jail|посадят|сажают", re.I)
MECHANIC_CATS = {"0-start-and-interaction", "game_basics", "preparing_for_the_game",
                 "music", "character_appearance"}

DEFINITION_RE = re.compile(r"что\s+так|что\s+знач|означа|расшифр|кто\s+так", re.I)


def glossary_lookup(query):
    """Если вопрос — про известный термин, вернуть ключ из GLOSSARY."""
    q = query.lower().replace("ё", "е")
    words = re.findall(r"[a-zа-я]+", q)
    core = [w for w in words if w not in STOPWORDS and len(w) >= 2]
    core = [LAT2CYR.get(w, w) for w in core]
    if not core:
        return None
    asking = bool(DEFINITION_RE.search(q))
    if not (asking or len(core) == 1):
        return None
    for w in core:
        if w in GLOSSARY:
            return w
        if w in FULL2ABBR:
            return FULL2ABBR[w]
    return None


def trim(text, limit=800):
    """Обрезает текст до ~limit символов, заканчивая на границе предложения."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    ends = list(re.finditer(r"[.!?:]\s|\n", cut))
    if ends:
        return cut[:ends[-1].end()].rstrip()
    return cut + "…"


# Русские окончания для лёгкого стемминга
ENDINGS = sorted([
    "иями", "рования", "ования", "циями", "ций", "ции", "ция", "цию", "циях",
    "ние", "ния", "ний", "тся", "ться", "ями", "ами", "ов", "ев", "ей", "ий",
    "ый", "ой", "ая", "яя", "ое", "ее", "ые", "ие", "ую", "юю", "ом", "ем",
    "ам", "ям", "ах", "ях", "ть", "ла", "ло", "ли", "ешь", "ишь", "ую", "ет",
    "ит", "ут", "ют", "ат", "ят", "ся", "сь", "ы", "и", "у", "ю", "е", "а",
], key=len, reverse=True)


def normalize(text):
    text = text.lower().replace("ё", "е")
    return re.sub(r"[^a-zа-я0-9 /]+", " ", text)


def stem(word):
    for end in ENDINGS:
        if len(word) > len(end) + 2 and word.endswith(end):
            return word[: -len(end)]
    return word


def tokenize(text):
    tokens = []
    for w in normalize(text).split():
        if not w or w in STOPWORDS:
            continue
        if w in LAT2CYR:
            tokens.append(LAT2CYR[w])
        tokens.append(stem(w) if len(w) > 4 else w)
    return tokens


SYN_STEM = {}
for _k, _v in SYNONYMS.items():
    _sk = stem(_k)
    if _sk and _sk not in SYN_STEM:
        SYN_STEM[_sk] = _v


def query_tokens(raw):
    raw = " " + raw.lower().replace("ё", "е") + " "
    expanded = raw
    for slang, full in SYNONYMS.items():
        if re.search(r"[^а-яa-z]" + slang + r"[^а-яa-z]", raw):
            expanded += " " + full
    # формы слов («руководителю» -> основа «руководител») — расшифровку добавляем и по основе
    for w in re.findall(r"[a-zа-я]+", raw):
        s = stem(w)
        if s in SYN_STEM:
            expanded += " " + SYN_STEM[s]
    return tokenize(expanded)


def token_in(t, tokens):
    """Совпадение по целому слову или основе (дом~дома, жалоб~жалобы)."""
    if t in tokens:
        return True
    if t in ABBR_TOKENS:  # жаргонные сокращения — только точное совпадение
        return False
    for tok in tokens:
        if len(t) >= 5 and len(tok) >= 5 and (tok.startswith(t) or t.startswith(tok)):
            return True
        if 3 <= len(t) <= 4 and len(tok) <= len(t) + 2 and tok.startswith(t):
            return True
        if 3 <= len(tok) <= 4 and len(t) <= len(tok) + 2 and t.startswith(tok):
            return True
    return False


def word_boundary_hit(term, text):
    """True, если term встречается в text как отдельное слово (не внутри слова)."""
    return re.search(r"(?<![а-яa-z0-9])" + re.escape(term) + r"(?![а-яa-z0-9])", text, re.I) is not None


# ---------------- БАЗА ЗНАНИЙ ----------------

class KnowledgeBase:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.docs = json.load(f)
        self.chunks = []
        for di, d in enumerate(self.docs):
            self.chunks.extend(self._split_doc(di, d))
        df = {}
        for c in self.chunks:
            for t in set(c["tokens"]):
                df[t] = df.get(t, 0) + 1
        n = max(1, len(self.chunks))
        self.idf = {t: 1.0 + 2.0 * math.log(1.0 + (n - cnt + 0.5) / (cnt + 0.5)) for t, cnt in df.items()}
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
                chunks.append((" ".join(buf), list(buf)))
                buf = [line]
            else:
                buf.append(line)
        if buf:
            chunks.append((" ".join(buf), list(buf)))
        out = []
        for ch, ch_lines in chunks:
            if len(ch) < 25:
                continue
            out.append({
                "doc_index": di,
                "category": doc["category"],
                "category_title": doc["category_title"],
                "title": doc["title"],
                "title_tok": set(tokenize(doc["title"])),
                "url": doc["url"],
                "text": ch,
                "lines": ch_lines,
                "tokens": tokenize(ch),
                "tokset": set(tokenize(ch)),
            })
        return out

    def search(self, query, top_k=5, org_titles=None, srv_prefer=None, srv_strict=False,
               punish_orgs=False):
        qt = query_tokens(query)
        if not qt:
            return []
        uniq = list(dict.fromkeys(qt))
        is_def = bool(DEFINITION_RE.search(query)) or (
            len(uniq) == 1 and (len(uniq[0]) <= 3 or uniq[0] in ABBR_TOKENS))
        orig_tokens = set(tokenize(query))
        ql_norm = normalize(query)
        scored = []
        for c in self.chunks:
            # если в вопросе упомянута организация — берём только её статьи
            if org_titles and not any(t in c["title"] for t in org_titles):
                continue
            matched = [t for t in uniq if token_in(t, c["tokset"])]
            title_tokens = c.get("title_tok") or set(tokenize(c["title"]))
            title_overlap = sum(1 for t in orig_tokens if token_in(t, title_tokens)) / max(len(orig_tokens), 1)
            if not matched and title_overlap < 0.34:
                continue
            matched_own = [t for t in matched if t in orig_tokens]
            # головной синоним от введённого слова («каптить» → «капт») считаем своим
            _extra = {SYN_HEAD[t] for t in matched_own if t in SYN_HEAD}
            own_tokens = set(matched_own) | (_extra & set(matched))
            matched_syn = [t for t in matched if t not in own_tokens]
            strong = [t for t in own_tokens if len(t) >= 4 or t in ABBR_TOKENS]
            if not strong and title_overlap >= 0.34:
                strong = ["", "", "", ""]
            w_own = sum(min(self.idf.get(t, 1.0), 9.0) for t in strong)
            w_syn = 0.45 * sum(min(self.idf.get(t, 1.0), 9.0)
                               for t in matched_syn if len(t) >= 4 or t in ABBR_TOKENS)
            score = w_own + w_syn
            # термин в начале блока (в заголовке пункта) — сильный сигнал
            if any(word_boundary_hit(t, c["text"][:120]) for t in strong):
                score *= 2.0
            # блок, где термин определяется («X — это...», «X (...»)
            for t in strong:
                if re.search(r"(?<![а-яa-z0-9])" + re.escape(t) + r"(?![а-яa-z0-9])\s*(?:\(|—|–|-)\s*(?:это|бой|использование|блок|запрещ|прави|оруж|наказан|персонаж|игрок|описание)?",
                             c["text"], re.I):
                    score *= 1.6 if not is_def else 2.5
                    break
            # вопрос «что такое X» — поднимаем фрагменты из статьи с терминами
            if is_def and "термин" in c["title"].lower():
                score *= 3.0
            # «система повышения …» — приоритет самим статьям о повышении
            if "систем" in uniq and "повыше" in uniq and re.search(r"повышен", c["title"], re.I):
                score *= 3.0
            # у части организаций «система повышения» названа иначе — «Критерии для
            # присвоения очередного специального звания» (СГБ) — тоже поднимаем
            elif "повыше" in uniq and re.search(r"критери\w*\s+для\s+присвоени|присвоени\w*\s+\w+\s+звания", c["title"], re.I):
                score += 6.0
            # вопрос про повышение в конкретной организации: чанки, где о повышении
            # ни слова, — мимо (например, «Тен-коды» выигрывал за счёт слова «система»)
            if "повыше" in uniq and org_titles:
                if re.search(r"повышен|присвоени|зван", c["title"] + "\n" + c["text"][:2500], re.I):
                    score *= 2.0
                else:
                    score *= 0.4
            # фраза целиком — бонус
            if normalize(query)[:60] in normalize(c["text"]):
                score *= 1.5
            # вопрос о наказании — разделы механики игры не в тему
            if PUNISH_INTENT_RE.search(query) and c["category"] in MECHANIC_CATS:
                score *= 0.35
            # «что будет за X» без упомянутой организации: статьи организаций и их
            # уставы не отвечают на общие вопросы о наказаниях — сильно занижаем
            if punish_orgs and re.match(r"(?:server\d+_orgs|org_guides|unofficial_orgs|factions)$", c["category"]):
                score *= 0.35
            # «кто руководитель …» — статьи с «Руководство» в названии вне конкуренции
            if re.search("руководител|руководств", ql_norm) and re.search("руководств", c["title"], re.I):
                score += 6.0
                score *= 1.8
            if "подразделен" in ql_norm and re.search("подразделен", c["title"], re.I):
                score *= 1.8
            # название статьи целиком покрывает смысл запроса («Бизнесы», «Таксист»)
            if title_tokens and len(title_tokens) >= 1 and \
                    sum(1 for t in title_tokens if token_in(t, set(uniq))) / len(title_tokens) >= 0.8:
                # «Капты», «Бизнесы» — запрос целиком совпадает с названием статьи:
                # полный бонус. Иначе бонус пропорционален доле запроса в названии,
                # иначе короткий заголовок «ОПГ» перекрывал «обязанности заместителей ОПГ»
                _cov = sum(1 for t in title_tokens if token_in(t, orig_tokens)) / max(len(orig_tokens), 1)
                score += 10 if len(orig_tokens) <= len(title_tokens) + 1 else 10 * min(1.0, _cov)
            # название начинается с искомого концепта («Клубы: …», «Зелёные зоны …»)
            _skip_pref = ("информа", "важно", "открыто", "закрыто", "матрешк", "rp")
            first_tok = None
            for _t in tokenize(c["title"]):
                if any(_t.startswith(p) or p.startswith(_t) for p in _skip_pref):
                    continue
                first_tok = _t
                break
            if first_tok and any(token_in(t, {first_tok}) for t in uniq):
                score += 3
            # совпадение с названием статьи — взвешенный редкостью слов бонус
            if title_overlap >= 0.5:
                score += 1.2 * sum(min(self.idf.get(t, 1.0), 9.0)
                                   for t in uniq if token_in(t, title_tokens))
            elif title_overlap >= 0.34:
                score += max(0.7 * sum(min(self.idf.get(t, 1.0), 9.0)
                                       for t in uniq if token_in(t, title_tokens)), 4)
            # доля именно пользовательских токенов запроса (синонимы не раздувают cover)
            cover = len(own_tokens & set(matched)) / max(len(orig_tokens), 1)
            score *= 0.6 + 0.4 * cover
            score /= 1.0 + len(c["text"]) / 3000.0
            # статьи организаций другого сервера: при явном «сервер N» другие
            # серверы исключаем, без номера — сильно занижаем (правила совпадают,
            # но отвечать случайным сервером было неверно)
            if srv_prefer is not None:
                _sm = re.match(r"server(\d+)_orgs", c["category"])
                if _sm and int(_sm.group(1)) != srv_prefer:
                    if srv_strict:
                        continue
                    # в орг-фильтре (#1 по умолчанию) чужие серверы ещё слабее:
                    # бусты заголовков «Система повышения» иначе перебивают #1
                    score *= 0.15 if org_titles is None else 0.06
            if os.environ.get("KB_DEBUG"):
                print(f"  DBG {score:7.2f} | {c['title'][:38]:40s} | own={w_own:.1f} syn={w_syn:.1f} "
                      f"cov={cover:.2f} to={title_overlap:.2f} first={first_tok} len={len(c['text'])}")
            scored.append((score, c))
        scored.sort(key=lambda x: -x[0])
        results = []
        per_doc = {}
        for score, c in scored:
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


SYN_HEAD = {}
for _k, _v in SYNONYMS.items():
    _kt = tokenize(_k)
    _vt = tokenize(_v)
    if _kt and _vt:
        SYN_HEAD.setdefault(_kt[0], _vt[0])

KB = KnowledgeBase(DATA_FILE)
GLOSSARY_DOC_INDEX = next((i for i, d in enumerate(KB.docs)
                           if "термин" in d["title"].lower()), 0)

# ---------------- ИЗВЛЕЧЕНИЕ РЕЛЕВАНТНЫХ ПРЕДЛОЖЕНИЙ ----------------

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def relevant_extract(text, qt, limit=450, boost=None):
    """Возвращает предложения фрагмента, в которых встречаются слова запроса."""
    qset = set(qt)
    boost = boost or set()
    sents = [(i, s.strip()) for i, s in enumerate(SENT_SPLIT.split(text)) if s.strip()]
    hits = []
    for i, s in sents:
        st = set(tokenize(s))
        sc = sum(2 if t in st and (len(t) >= 4 or t in ABBR_TOKENS) else 1
                 for t in qset if token_in(t, st))
        for b in boost:
            if token_in(b, st):
                sc += 4
        if sc:
            hits.append((i, sc, s))
    if not hits:
        return None
    hits.sort(key=lambda x: (-x[1], x[0]))
    picked, used = [], 0
    for i, sc, s in hits:
        if used + len(s) > limit:
            continue
        picked.append(i)
        used += len(s)
        if used >= 220:
            break
    return "\n".join(s for i, s in sorted(sents) if i in set(picked))


# ---------------- GEMINI (опционально) ----------------

GEMINI_SYS = (
    "Ты — «Матрешка Ассистент», помощник по правилам игрового проекта Matreshka RP. "
    "Отвечай ТОЛЬКО на основе приведённого контекста с правилами. "
    "Указывай номера пунктов правил (например «согласно п. 3.7»). "
    "Если в контексте нет ответа, так и скажи и посоветуй задать вопрос администрации через /rep или на forum.matrp.ru. "
    "Если вопрос вообще не про Матрешку РП и её правила — вежливо объясни, что ты отвечаешь только про правила проекта. "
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
    "Просто напиши свой вопрос текстом — например: «что такое мг» или «как подать жалобу». "
    "Или выбери раздел в меню 👇\n\n"
    "📝 Хочешь подать заявку на пост — жми «📝 Подать заявку» в меню или напиши /apply.\n"
    "🌐 В меню есть список всех серверов (#1–#34): у каждого — свой раздел организаций.\n"
    "Меню команд — по кнопке ☰ рядом с полем ввода."
)


def rules_hub_keyboard():
    """Хаб под кнопкой «Общие правила серверов»: правила всех категорий + ссылки."""
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("📜 Статьи общих правил серверов", callback_data="cat:server_rules"))
    for key, label in RULES_HUB_ITEMS:
        kb.add(types.InlineKeyboardButton(label, callback_data=f"cat:{key}"))
    kb.add(types.InlineKeyboardButton("🔗 Форум и официальные сайты", callback_data="links"))
    kb.add(types.InlineKeyboardButton("📚 Другие разделы", callback_data="more_cats"))
    kb.add(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
    return kb


def main_menu_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("📜 Общие правила серверов", callback_data="rules_hub"))
    kb.add(types.InlineKeyboardButton("📝 Подать заявку", callback_data="apply"))
    kb.add(types.InlineKeyboardButton("🌐 Серверы (#1–#34)", callback_data="servers"))
    kb.add(types.InlineKeyboardButton("❓ Как задать вопрос", callback_data="howto"))
    if monitor:
        kb.add(types.InlineKeyboardButton("🏠 Слёты недвижимости", callback_data="slet_menu"))
    return kb


FORUM_URL = "https://forum.matrp.ru/"
SITE_URL = "https://matrp.com/"
SUPPORT_URL = "https://support.matrp.ru/"


CAT_PAGE_SIZE = 60  # Telegram не даёт больше 100 кнопок на клавиатуру


def cat_keyboard(cat_key, page=0):
    docs = KB.by_cat.get(cat_key, [])
    pages = max(1, math.ceil(len(docs) / CAT_PAGE_SIZE))
    page = max(0, min(page, pages - 1))
    chunk = docs[page * CAT_PAGE_SIZE:(page + 1) * CAT_PAGE_SIZE]
    kb = types.InlineKeyboardMarkup(row_width=2)
    for di in chunk:
        d = KB.docs[di]
        kb.add(types.InlineKeyboardButton(clip(d["title"], 58), callback_data=f"art:{di}"))
    nav = []
    if pages > 1:
        if page > 0:
            nav.append(types.InlineKeyboardButton("⏪ Назад", callback_data=f"catp:{cat_key}:{page - 1}"))
        nav.append(types.InlineKeyboardButton(f"{page + 1}/{pages}", callback_data="noop"))
        if page < pages - 1:
            nav.append(types.InlineKeyboardButton("Вперёд ⏩", callback_data=f"catp:{cat_key}:{page + 1}"))
    if nav:
        kb.row(*nav)
    kb.add(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
    return kb


SRV_COUNT = 34


def servers_keyboard():
    kb = types.InlineKeyboardMarkup()
    row = []
    for n in range(1, SRV_COUNT + 1):
        row.append(types.InlineKeyboardButton(f"#{n}", callback_data=f"srv:{n}"))
        if len(row) == 6:
            kb.row(*row)
            row = []
    if row:
        kb.row(*row)
    kb.row(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
    return kb


def server_card(n):
    text = (
        f"🌐 Сервер #{n} — Matreshka RP\n\n"
        "Общие правила одинаковы для всех серверов. Полезные разделы:\n"
        "• 📜 Общие правила серверов\n"
        "• 📩 Правила подачи жалоб\n"
        "• 🏢 Организации этого сервера\n\n"
        "Форум и сайт откроются кнопками ниже — там гайды, обсуждения, "
        "набор в организации и статус серверов."
    )
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("📜 Общие правила серверов", callback_data="cat:server_rules"))
    kb.add(types.InlineKeyboardButton(f"🏢 Организации (Сервер #{n})", callback_data=f"orgs:{n}"))
    kb.add(types.InlineKeyboardButton("💬 Открыть форум", url=FORUM_URL))
    kb.add(types.InlineKeyboardButton("🖥 Открыть сайт", url=SITE_URL))
    kb.row(types.InlineKeyboardButton("⬅️ К серверам", callback_data="servers"),
           types.InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return text, kb



# --- Плашки организаций Сервера #1 (группировка статей по организациям) ---

ORG_KEYS = [
    ("gov", "🏛 Правительство"),
    ("police", "👮 Полиция"),
    ("sgb", "🕵 СГБ"),
    ("mchs", "🚒 МЧС"),
    ("hospital", "🏥 Больница"),
    ("army", "🎖 Армия"),
    ("gtrk", "📡 ГТРК Темп"),
]
ORG_ILLEGAL_KEYS = [
    ("offniki", "🕶 ОПГ Оффники"),
    ("tambovskoe", "🕶 ОПГ Тамбовское"),
    ("kavkazskoe", "🕶 ОПГ Кавказское"),
]
ORG_KEY2SLUG = {"gov": "pravitelstvo-oblasti", "army": "armia", "hospital": "gorodskaa-bolnica", "gtrk": "gtrk-temp", "police": "policia", "sgb": "sgb", "mchs": "mcs", "offniki": "opg-offniki", "tambovskoe": "opg-tambovskoe", "kavkazskoe": "opg-kavkazskoe"}
ORG_FORUMS = {
    1: {"gov": "40", "army": "42", "hospital": "45", "gtrk": "47", "police": "49", "sgb": "51", "mchs": "69", "offniki": "52", "tambovskoe": "53", "kavkazskoe": "72"},
    2: {"gov": "41", "army": "43", "hospital": "44", "gtrk": "46", "police": "48", "sgb": "50", "mchs": "70", "offniki": "55", "tambovskoe": "54", "kavkazskoe": "71"},
    3: {"gov": "87", "army": "88", "hospital": "89", "gtrk": "90", "police": "91", "sgb": "92", "mchs": "93", "offniki": "94", "tambovskoe": "95", "kavkazskoe": "96"},
    4: {"gov": "113", "army": "114", "hospital": "115", "gtrk": "116", "police": "117", "sgb": "118", "mchs": "119", "offniki": "120", "tambovskoe": "121", "kavkazskoe": "122"},
    5: {"gov": "166", "army": "167", "hospital": "168", "gtrk": "169", "police": "170", "sgb": "171", "mchs": "172", "offniki": "173", "tambovskoe": "174", "kavkazskoe": "175"},
    6: {"gov": "197", "army": "198", "hospital": "199", "gtrk": "200", "police": "201", "sgb": "202", "mchs": "203", "offniki": "205", "tambovskoe": "206", "kavkazskoe": "207"},
    7: {"gov": "224", "army": "225", "hospital": "226", "gtrk": "227", "police": "228", "sgb": "229", "mchs": "230", "offniki": "232", "tambovskoe": "233", "kavkazskoe": "234"},
    8: {"gov": "252", "army": "253", "hospital": "254", "gtrk": "255", "police": "256", "sgb": "257", "mchs": "258", "offniki": "263", "tambovskoe": "264", "kavkazskoe": "265"},
    9: {"gov": "279", "army": "280", "hospital": "281", "gtrk": "282", "police": "283", "sgb": "284", "mchs": "285", "offniki": "287", "tambovskoe": "288", "kavkazskoe": "289"},
    10: {"gov": "306", "army": "307", "hospital": "308", "gtrk": "309", "police": "310", "sgb": "311", "mchs": "312", "offniki": "314", "tambovskoe": "315", "kavkazskoe": "316"},
    11: {"gov": "349", "army": "350", "hospital": "351", "gtrk": "352", "police": "353", "sgb": "354", "mchs": "355", "offniki": "356", "tambovskoe": "357", "kavkazskoe": "358"},
    12: {"gov": "372", "army": "373", "hospital": "374", "gtrk": "375", "police": "376", "sgb": "377", "mchs": "378", "offniki": "380", "tambovskoe": "381", "kavkazskoe": "382"},
    13: {"gov": "401", "army": "402", "hospital": "403", "gtrk": "404", "police": "405", "sgb": "406", "mchs": "407", "offniki": "409", "tambovskoe": "410", "kavkazskoe": "411"},
    14: {"gov": "429", "army": "430", "hospital": "431", "gtrk": "432", "police": "433", "sgb": "434", "mchs": "435", "offniki": "437", "tambovskoe": "438", "kavkazskoe": "439"},
    15: {"gov": "457", "army": "458", "hospital": "459", "gtrk": "460", "police": "461", "sgb": "462", "mchs": "463", "offniki": "465", "tambovskoe": "466", "kavkazskoe": "467"},
    16: {"gov": "483", "army": "484", "hospital": "485", "gtrk": "486", "police": "487", "sgb": "488", "mchs": "489", "offniki": "491", "tambovskoe": "492", "kavkazskoe": "493"},
    17: {"gov": "736", "army": "737", "hospital": "738", "gtrk": "739", "police": "740", "sgb": "741", "mchs": "742", "offniki": "744", "tambovskoe": "745", "kavkazskoe": "746"},
    18: {"gov": "1080", "army": "1081", "hospital": "1082", "gtrk": "1083", "police": "1084", "sgb": "1085", "mchs": "1086", "offniki": "1088", "tambovskoe": "1089", "kavkazskoe": "1090"},
    19: {"gov": "1199", "army": "1200", "hospital": "1201", "gtrk": "1202", "police": "1203", "sgb": "1204", "mchs": "1205", "offniki": "1207", "tambovskoe": "1208", "kavkazskoe": "1209"},
    20: {"gov": "1385", "army": "1386", "hospital": "1387", "gtrk": "1388", "police": "1389", "sgb": "1390", "mchs": "1391", "offniki": "1393", "tambovskoe": "1394", "kavkazskoe": "1395"},
    21: {"gov": "1469", "army": "1470", "hospital": "1471", "gtrk": "1472", "police": "1473", "sgb": "1474", "mchs": "1475", "offniki": "1477", "tambovskoe": "1478", "kavkazskoe": "1479"},
    22: {"gov": "1547", "army": "1548", "hospital": "1549", "gtrk": "1550", "police": "1551", "sgb": "1552", "mchs": "1553", "offniki": "1555", "tambovskoe": "1556", "kavkazskoe": "1557"},
    23: {"gov": "1583", "army": "1584", "hospital": "1585", "gtrk": "1586", "police": "1587", "sgb": "1588", "mchs": "1589", "offniki": "1591", "tambovskoe": "1592", "kavkazskoe": "1593"},
    24: {"gov": "1736", "army": "1737", "hospital": "1738", "gtrk": "1739", "police": "1740", "sgb": "1741", "mchs": "1742", "offniki": "1744", "tambovskoe": "1745", "kavkazskoe": "1746"},
    25: {"gov": "1981", "army": "1982", "hospital": "1983", "gtrk": "1984", "police": "1985", "sgb": "1986", "mchs": "1987", "offniki": "1989", "tambovskoe": "1990", "kavkazskoe": "1991"},
    26: {"gov": "2097", "army": "2098", "hospital": "2099", "gtrk": "2100", "police": "2101", "sgb": "2102", "mchs": "2103", "offniki": "2105", "tambovskoe": "2106", "kavkazskoe": "2107"},
    27: {"gov": "2285", "army": "2286", "hospital": "2287", "gtrk": "2288", "police": "2289", "sgb": "2290", "mchs": "2291", "offniki": "2293", "tambovskoe": "2294", "kavkazskoe": "2295"},
    28: {"gov": "2657", "army": "2658", "hospital": "2659", "gtrk": "2660", "police": "2661", "sgb": "2662", "mchs": "2663", "offniki": "2665", "tambovskoe": "2666", "kavkazskoe": "2667"},
    29: {"gov": "2719", "army": "2720", "hospital": "2721", "gtrk": "2722", "police": "2723", "sgb": "2724", "mchs": "2725", "offniki": "2727", "tambovskoe": "2728", "kavkazskoe": "2729"},
    30: {"gov": "3196", "army": "3197", "hospital": "3198", "gtrk": "3199", "police": "3200", "sgb": "3201", "mchs": "3202", "offniki": "3204", "tambovskoe": "3205", "kavkazskoe": "3206"},
    31: {"gov": "3229", "army": "3230", "hospital": "3231", "gtrk": "3232", "police": "3233", "sgb": "3234", "mchs": "3235", "offniki": "3237", "tambovskoe": "3238", "kavkazskoe": "3239"},
    32: {"gov": "3264", "army": "3265", "hospital": "3266", "gtrk": "3267", "police": "3268", "sgb": "3269", "mchs": "3270", "offniki": "3272", "tambovskoe": "3273", "kavkazskoe": "3274"},
    33: {"gov": "3293", "army": "3294", "hospital": "3295", "gtrk": "3296", "police": "3297", "sgb": "3298", "mchs": "3299", "offniki": "3301", "tambovskoe": "3302", "kavkazskoe": "3303"},
    34: {"gov": "3376", "army": "3377", "hospital": "3378", "gtrk": "3379", "police": "3380", "sgb": "3381", "mchs": "3382", "offniki": "3384", "tambovskoe": "3385", "kavkazskoe": "3386"},
}

ORG_LABELS = dict(ORG_KEYS + ORG_ILLEGAL_KEYS)
ORG_PATTERNS = {
    "police": re.compile(r"полиц|\bпд\b", re.I),
    "sgb": re.compile(r"\bсгб\b|усгб", re.I),
    "mchs": re.compile(r"мчс|спасател|пожарн", re.I),
    "hospital": re.compile(r"больниц", re.I),
    "army": re.compile(r"армия|армейск|воинск", re.I),
    "gov": re.compile(r"правительств|\bмэри\b|\bмэр\b|выбор|партии", re.I),
    "gtrk": re.compile(r"гтрк|\bтемп\b|эфир", re.I),
    "offniki": re.compile(r"оффник", re.I),
    "tambovskoe": re.compile(r"тамбов", re.I),
    "kavkazskoe": re.compile(r"кавказ", re.I),
}


def org_docs_by_key(key, server_n=1):
    """Статьи организации по заголовку: для #1 — server1_orgs, для #N — serverN_orgs."""
    pat = ORG_PATTERNS.get(key)
    if not pat:
        return []
    cat = "server1_orgs" if server_n == 1 else f"server{server_n}_orgs"
    return [di for di in KB.by_cat.get(cat, []) if pat.search(KB.docs[di]["title"])]


def org_general_docs(server_n=1):
    """Статьи организации-каталога сервера N, не привязанные к конкретной организации."""
    cat = "server1_orgs" if server_n == 1 else f"server{server_n}_orgs"
    return [di for di in KB.by_cat.get(cat, [])
            if not any(p.search(KB.docs[di]["title"]) for p in ORG_PATTERNS.values())]


def org_article_label(title):
    """Из «Полиция — Устав» делает «Устав»; префиксы статуса убирает."""
    t = re.sub(r"^\s*(?:ИНФОРМАЦИЯ|ВАЖНО|ОТКРЫТО|ЗАКРЫТО)\s+", "", title, flags=re.I)
    parts = re.split(r"\s+[—-]\s+|\s+//\s+", t, maxsplit=1)
    return clip(parts[1].strip() if len(parts) > 1 and parts[1].strip() else t, 58)


def orgs_menu_keyboard(server_n=1):
    kb = types.InlineKeyboardMarkup(row_width=2)
    gos_cnt = sum(len(org_docs_by_key(k, server_n)) for k, _ in ORG_KEYS)
    ill_cnt = sum(len(org_docs_by_key(k, server_n)) for k, _ in ORG_ILLEGAL_KEYS)
    kb.add(types.InlineKeyboardButton(f"🏛 Государственные · {gos_cnt}", callback_data=f"orgg:gos:{server_n}"))
    kb.add(types.InlineKeyboardButton(f"🕶 Нелегальные (ОПГ) · {ill_cnt}", callback_data=f"orgg:ill:{server_n}"))
    n_gen = len(org_general_docs(server_n))
    if n_gen:
        kb.add(types.InlineKeyboardButton(f"📋 Прочее · {n_gen}", callback_data=f"org:general:{server_n}"))
    if server_n != 1:
        kb.add(types.InlineKeyboardButton("📋 Общие правила организаций", callback_data="orgs:1"))
        kb.add(types.InlineKeyboardButton(f"📃 Все статьи (Сервер #{server_n})",
                                          callback_data=f"catp:server{server_n}_orgs:0"))
    kb.add(types.InlineKeyboardButton("⬅️ К серверам", callback_data="servers"))
    kb.add(types.InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return kb


def orgs_group_keyboard(group, server_n=1):
    """Плашки организаций одной группы: 'gos' — государственные, 'ill' — нелегальные."""
    keys = ORG_KEYS if group == "gos" else ORG_ILLEGAL_KEYS
    kb = types.InlineKeyboardMarkup(row_width=2)
    for key, label in keys:
        cnt = len(org_docs_by_key(key, server_n))
        suffix = f" · {cnt}" if cnt else ""
        kb.add(types.InlineKeyboardButton(f"{label}{suffix}", callback_data=f"org:{key}:{server_n}"))
    kb.add(types.InlineKeyboardButton("⬅️ Все организации", callback_data=f"orgs:{server_n}"))
    kb.add(types.InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return kb


def org_articles_keyboard(key, page=0, server_n=1):
    docs = org_general_docs(server_n) if key == "general" else org_docs_by_key(key, server_n)
    pages = max(1, math.ceil(len(docs) / CAT_PAGE_SIZE))
    page = max(0, min(page, pages - 1))
    chunk = docs[page * CAT_PAGE_SIZE:(page + 1) * CAT_PAGE_SIZE]
    kb = types.InlineKeyboardMarkup(row_width=1)
    for di in chunk:
        kb.add(types.InlineKeyboardButton(org_article_label(KB.docs[di]["title"]),
                                          callback_data=f"art:{di}"))
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(types.InlineKeyboardButton("⏪ Назад", callback_data=f"orgp:{key}:{server_n}:{page - 1}"))
        nav.append(types.InlineKeyboardButton(f"{page + 1}/{pages}", callback_data="noop"))
        if page < pages - 1:
            nav.append(types.InlineKeyboardButton("Вперёд ⏩", callback_data=f"orgp:{key}:{server_n}:{page + 1}"))
        kb.row(*nav)
    if server_n != 1 and key != "general":
        kb.add(types.InlineKeyboardButton("📋 Общие правила этой организации", callback_data=f"orgc:{key}:{server_n}:0"))
    forum = ORG_FORUMS.get(server_n, {}).get(key)
    if forum:
        url = f"https://forum.matrp.ru/index.php?forums/{ORG_KEY2SLUG.get(key, 'policia')}.{forum}/"
        kb.add(types.InlineKeyboardButton("💬 Форум организации", url=url))
    kb.row(types.InlineKeyboardButton("⬅️ Организации", callback_data=f"orgs:{server_n}"),
           types.InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return kb


def org_common_keyboard(key, page=0, back_cb=None, server_n=1):
    """Общие (серверу #1) статьи организации — правила едины для всех серверов."""
    docs = org_docs_by_key(key, 1)
    pages = max(1, math.ceil(len(docs) / CAT_PAGE_SIZE))
    page = max(0, min(page, pages - 1))
    chunk = docs[page * CAT_PAGE_SIZE:(page + 1) * CAT_PAGE_SIZE]
    kb = types.InlineKeyboardMarkup(row_width=1)
    for di in chunk:
        kb.add(types.InlineKeyboardButton(org_article_label(KB.docs[di]["title"]),
                                          callback_data=f"art:{di}"))
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(types.InlineKeyboardButton("⏪ Назад", callback_data=f"orgc:{key}:{server_n}:{page - 1}"))
        nav.append(types.InlineKeyboardButton(f"{page + 1}/{pages}", callback_data="noop"))
        if page < pages - 1:
            nav.append(types.InlineKeyboardButton("Вперёд ⏩", callback_data=f"orgc:{key}:{server_n}:{page + 1}"))
        kb.row(*nav)
    kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data=(back_cb or "orgs:1")))
    return kb


def clip(text, n):
    return text if len(text) <= n else text[: n - 1] + "…"


@bot.message_handler(commands=["start", "help"])
def cmd_start(message):
    bot.send_message(message.chat.id, WELCOME, reply_markup=main_menu_keyboard())


@bot.message_handler(commands=["topics"])
def cmd_topics(message):
    kb = types.InlineKeyboardMarkup(row_width=2)
    for key, label in ALL_CATEGORIES:
        kb.add(types.InlineKeyboardButton(label, callback_data=f"cat:{key}"))
    kb.add(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
    bot.send_message(message.chat.id, "Все разделы базы знаний:", reply_markup=kb)


@bot.message_handler(commands=["ping"])
def cmd_ping(message):
    bot.send_message(message.chat.id, f"✅ Жив. Статей в базе: {len(KB.docs)}.")


@bot.callback_query_handler(func=lambda c: True)
def on_callback(call):
    data = call.data
    try:
        if data.startswith("slet_") and monitor:
            monitor.on_callback(bot, call)
            return
        if data == "menu":
            bot.edit_message_text(WELCOME, call.message.chat.id, call.message.message_id,
                                  reply_markup=main_menu_keyboard())
        elif data == "rules_hub":
            bot.edit_message_text("📜 Правила — выбери раздел:",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=rules_hub_keyboard())
            bot.answer_callback_query(call.id)
            return
        elif data == "no_form":
            APPLY_STATE.pop(call.message.chat.id, None)
            bot.edit_message_text("Хорошо! Задавай вопрос текстом — найду нужные пункты правил.",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        elif data == "apply_form":
            form = APPLY_STATE.get(call.message.chat.id, {}).get("pending")
            APPLY_STATE.pop(call.message.chat.id, None)
            bot.edit_message_text("📝 Отлично, веду заявку по твоей форме.",
                                  call.message.chat.id, call.message.message_id)
            if form:
                apply_start(call.message.chat.id, form=form)
            else:
                apply_start(call.message.chat.id)
            bot.answer_callback_query(call.id)
            return
        elif data == "apply":
            bot.edit_message_text("📝 Ок.",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            apply_start(call.message.chat.id)
            return
        elif data == "howto":
            bot.edit_message_text(
                "Напиши вопрос обычным текстом, любыми словами:\n"
                "• «что такое мг»\n"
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
        elif data == "servers":
            bot.edit_message_text("🌐 Выбери сервер:", call.message.chat.id,
                                  call.message.message_id, reply_markup=servers_keyboard())
        elif data.startswith("srv:"):
            try:
                n = max(1, min(34, int(data[4:])))
            except ValueError:
                bot.answer_callback_query(call.id)
                return
            text, kb = server_card(n)
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                                  reply_markup=kb, disable_web_page_preview=True)
        elif data == "links":
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(types.InlineKeyboardButton("💬 Форум Matreshka RP", url=FORUM_URL))
            kb.add(types.InlineKeyboardButton("📖 База знаний (официальные правила)", url=SUPPORT_URL))
            kb.add(types.InlineKeyboardButton("🖥 Сайт Matreshka RP", url=SITE_URL))
            kb.row(types.InlineKeyboardButton("⬅️ В меню", callback_data="menu"))
            bot.edit_message_text(
                "🔗 Официальные ресурсы Matreshka RP:\n\n"
                "• Форум — обсуждения, гайды, набор в организации\n"
                "• База знаний — официальные правила и статьи\n"
                "• Сайт — регистрация и информация о проекте",
                call.message.chat.id, call.message.message_id,
                reply_markup=kb, disable_web_page_preview=True)
        elif data == "noop":
            bot.answer_callback_query(call.id)
            return
        elif data.startswith("catp:"):
            _, cat_key, page = data.split(":", 2)
            docs = KB.by_cat.get(cat_key, [])
            if cat_key.startswith("server") and cat_key.endswith("_orgs"):
                label = f"Организации Сервера #{cat_key[6:-5] if cat_key != 'server1_orgs' else '1'}"
            else:
                label = dict(ALL_CATEGORIES).get(cat_key, cat_key)
            bot.edit_message_text(f"Раздел «{label}». Выбери тему (страница {int(page) + 1}):",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=cat_keyboard(cat_key, int(page)))
        elif data == "orgs" or data.startswith("orgs:"):
            server_n = 1
            if ":" in data:
                try:
                    server_n = max(1, min(34, int(data.split(":", 1)[1])))
                except ValueError:
                    server_n = 1
            bot.edit_message_text(f"🏢 Организации Сервера #{server_n} — выбери группу:",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=orgs_menu_keyboard(server_n))
        elif data.startswith("org:"):
            parts = data[4:].split(":")
            okey = parts[0]
            server_n = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
            server_n = max(1, min(34, server_n))
            odocs = org_general_docs(server_n) if okey == "general" else org_docs_by_key(okey, server_n)
            label = ORG_LABELS.get(okey, "📋 Прочее")
            if not odocs:
                txt = f"{label} (Сервер #{server_n})"
                if server_n != 1:
                    txt += "\n\nСпецифичных статей для этого сервера пока нет — загляни в общие правила или на форум организации."
                else:
                    txt += "\n\nСтатей пока нет."
                bot.edit_message_text(txt, call.message.chat.id, call.message.message_id,
                                      reply_markup=org_articles_keyboard(okey, 0, server_n))
                bot.answer_callback_query(call.id)
                return
            bot.edit_message_text(f"{label} (Сервер #{server_n}) — выбери тему:",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=org_articles_keyboard(okey, 0, server_n))
            bot.answer_callback_query(call.id)
            return
        elif data.startswith("orgp:"):
            parts = data[5:].split(":")
            okey = parts[0]
            if len(parts) >= 3 and parts[1].isdigit() and parts[2].lstrip('-').isdigit():
                server_n, opage = int(parts[1]), int(parts[2])
            elif len(parts) == 2 and parts[1].lstrip('-').isdigit():
                server_n, opage = 1, int(parts[1])   # старый формат orgp:key:page
            else:
                server_n, opage = 1, 0
            server_n = max(1, min(34, server_n))
            label = ORG_LABELS.get(okey, "📋 Прочее")
            bot.edit_message_text(f"{label} (Сервер #{server_n}) — выбери тему (страница {max(0, opage) + 1}):",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=org_articles_keyboard(okey, max(0, opage), server_n))
        elif data.startswith("orgc:"):
            parts = data[5:].split(":")
            okey = parts[0]
            if len(parts) >= 3 and parts[1].isdigit() and parts[2].lstrip('-').isdigit():
                server_n, opage = int(parts[1]), int(parts[2])
            elif len(parts) == 2 and parts[1].lstrip('-').isdigit():
                server_n, opage = 1, int(parts[1])
            else:
                server_n, opage = 1, 0
            server_n = max(1, min(34, server_n))
            label = ORG_LABELS.get(okey, "📋 Прочее")
            bot.edit_message_text(f"{label} — общие правила (актуальны для всех серверов):",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=org_common_keyboard(okey, max(0, opage),
                                                                   back_cb=f"org:{okey}:{server_n}",
                                                                   server_n=server_n))
        elif data.startswith("orgg:"):
            parts = data[5:].split(":")
            group = parts[0] if parts[0] in ("gos", "ill") else "gos"
            try:
                server_n = max(1, min(34, int(parts[1]))) if len(parts) > 1 and parts[1].isdigit() else 1
            except Exception:
                server_n = 1
            title = "🏛 Государственные организации" if group == "gos" else "🕶 Нелегальные организации (ОПГ)"
            bot.edit_message_text(f"{title} (Сервер #{server_n}) — выбери организацию:",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=orgs_group_keyboard(group, server_n))
            bot.answer_callback_query(call.id)
            return
        elif data.startswith("cat:"):
            cat_key = data[4:]
            docs = KB.by_cat.get(cat_key, [])
            label = dict(ALL_CATEGORIES).get(cat_key, cat_key)
            if cat_key == "server1_orgs" and docs:
                bot.edit_message_text("🏢 Организации Сервера #1 — выбери группу:",
                                      call.message.chat.id, call.message.message_id,
                                      reply_markup=orgs_menu_keyboard())
                bot.answer_callback_query(call.id)
                return
            if not docs:
                bot.edit_message_text("В этом разделе пока нет статей.", call.message.chat.id,
                                      call.message.message_id, reply_markup=main_menu_keyboard())
                return
            bot.edit_message_text(f"Раздел «{label}». Выбери тему:", call.message.chat.id,
                                  call.message.message_id, reply_markup=cat_keyboard(cat_key, 0))
        elif data.startswith("art:"):
            try:
                di = int(data[4:])
            except ValueError:
                bot.answer_callback_query(call.id)
                return
            send_doc(call.message.chat.id, di)
            bot.answer_callback_query(call.id)
            return
        bot.answer_callback_query(call.id)
    except Exception as e:
        print("Ошибка колбэка", data, repr(e), flush=True)
        try:
            bot.answer_callback_query(call.id)
        except Exception:
            pass


def send_doc(chat_id, di):
    if not isinstance(di, int) or not (0 <= di < len(KB.docs)):
        bot.send_message(chat_id,
                         "Не нашёл такую статью 🤔 Открой раздел через меню — там актуальный список.",
                         reply_markup=main_menu_keyboard(), disable_web_page_preview=True)
        return
    d = KB.docs[di]
    src_link = ('\n\n🔗 Источник: <a href="' + _esc(d["url"]).replace('"', "%22")
                + '">ОРИГИНАЛ СТАТЬИ</a>')
    head = "📖 " + _esc(d["category_title"]) + " — " + _esc(d["title"]) + "\n\n"
    if len(head) + len(_esc(d["text"])) + len(src_link) <= MAX_MESSAGE_LEN:
        bot.send_message(chat_id, head + _esc(d["text"]) + src_link,
                         parse_mode="HTML", disable_web_page_preview=True)
        return
    # режем по границе строки (до экранирования), ссылку-слово ставим в конец последней части
    parts, buf = [], ""
    for ln in d["text"].split("\n"):
        while len(ln) > MAX_MESSAGE_LEN:
            parts.append(ln[:MAX_MESSAGE_LEN])
            ln = ln[MAX_MESSAGE_LEN:]
        if len(buf) + len(ln) + 1 > MAX_MESSAGE_LEN - 40:
            parts.append(buf)
            buf = ln
        else:
            buf = f"{buf}\n{ln}" if buf else ln
    if buf:
        parts.append(buf)
    if not parts:
        parts = ["?"]
    for idx, p in enumerate(parts):
        pre = head if idx == 0 else ""
        tail = src_link if idx == len(parts) - 1 else ""
        bot.send_message(chat_id, pre + _esc(p) + tail,
                         parse_mode="HTML", disable_web_page_preview=True)


# ---------------- ОТВЕТ НА ВОПРОС ----------------

def menu_btn():
    kb_btn = types.InlineKeyboardMarkup()
    kb_btn.add(types.InlineKeyboardButton("📚 Открыть меню разделов", callback_data="menu"))
    return kb_btn


ROUTES = [
    (re.compile(r"жалоб.*администрац|администрац.*жалоб|жалоб.{0,15}админ|на админ"), "жалобы на администрацию"),
    (re.compile(r"вступ.{0,20}опг|опг.{0,20}вступ|вступ.{0,20}банд|вступ.{0,20}гетто|вступ.{0,20}нелегаль"), "вступление в опг"),
    (re.compile(r"вступ.{0,20}(полиц|фрак|армия|больниц|правительств|сгб|мчс|гтрк)"), "вступление во фракцию"),
    (re.compile(r"жалоб.*лидер|лидер.*жалоб"), "жалобы на лидеров"),
    (re.compile(r"лидерку|лидерск\w*\s+акк|пост\s+лидер|стать\s+лидером|взять\s+лидер|получить\s+лидер|место\s+лидер"), "как стать лидером"),
    # у СГБ «система повышения» называется «Критерии для присвоения очередного
    # специального звания» — ведём туда напрямую, иначе выигрывают «Тен-коды»
    (re.compile(r"(?:сгб|усгб).{0,40}повышен|повышен.{0,30}(?:сгб|усгб)|повыситься\s+(?:в|у)\s+(?:сгб|усгб)"), "критерии для присвоения очередного специального звания"),
    (re.compile(r"обжаловать|обжалование|оспорить|оспарива|снять наказание|как вернуть"), "обжалования наказаний"),
    (re.compile(r"правила?\s+сервер\w*"), "общие правила серверов"),
    (re.compile(r"\bглоссарий\b|\bсправочник\b"), "терминах"),
    (re.compile(r"\bкоап\b|кодекс\s+об\s+административн|административн"), "полиция — коап"),
    (re.compile(r"\bфп\b|федеральн\w*\s+постановлен"), "полиция — федеральное постановление"),
    (re.compile(r"\bук\b|уголовн"), "полиция — ук рф"),
    (re.compile(r"жалоб"), "жалобы на игроков"),
]


def route_doc(q):
    """Прямая маршрутизация: вопрос про жалобу → нужная статья раздела «Жалобы»."""
    ql = " " + normalize(q) + " "
    for pat, title_part in ROUTES:
        if pat.search(ql):
            for di, d in enumerate(KB.docs):
                if title_part in d["title"].lower():
                    return di
    return None


# --- Разделение статей «Система повышения» по организациям ---
# Если в вопросе упомянута организация, поиск ведётся только по её статьям —
# так требования одной организации не смешиваются с требованиями другой.

ORG_DOCS = [
    (re.compile(r"оффник\w*", re.I), "Оффники"),
    (re.compile(r"кавказ\w*", re.I), "Кавказское"),
    (re.compile(r"тамбов\w*", re.I), "Тамбовское"),
    (re.compile(r"арм\w*|воинск", re.I), "Армия"),
    (re.compile(r"мчс|спасател|пожарн|тушени|тушит|пожаров", re.I), "МЧС"),
    (re.compile(r"сгб|усгб|безопасност", re.I), "СГБ"),
    (re.compile(r"полиц|\bпд\b", re.I), "Полиция"),
    (re.compile(r"больниц|медиц|медик|врач|фельдшер|парамедик|интерн", re.I), "Больница"),
    (re.compile(r"гтрк|телевиден|корреспондент|журналист|радиостанц|\bтемп\b", re.I), "ГТРК"),
    (re.compile(r"правительств|мэри|мэр[аеуи]|\bмэр\b|губернатор", re.I), "Правительство"),
    (re.compile(r"нелегаль|опг|банд|гетто|вор\s+в\s+законе|масть|пацан|шнырь|фраер|барыга|братк", re.I), "нелегальных структур"),
]


def detect_org(q):
    """Определяет организацию из вопроса (для статей «Система повышения» и подобных)."""
    ql = normalize(q)
    for pat, key in ORG_DOCS:
        if pat.search(ql):
            return key
    return None


RANK_WORDS = {
    "рядовой", "ефрейтор", "сержант", "старшина", "прапорщик",
    "лейтенант", "капитан", "майор", "подполковник", "полковник", "генерал",
    "интерн", "парамедик", "фельдшер", "врач", "хирург",
    "пацан", "шнырь", "фраер", "барыга", "блатной", "свояк", "братан", "браток",
    "смотрящий", "вор",
    "практикант", "фотограф", "журналист", "корреспондент",
    "водитель", "охранник", "секретарь", "начальник", "курсант", "рекрут",
}


def rank_boost_tokens(q):
    """Токены запроса, соответствующие званиям/должностям — их повышаем в весе."""
    out = set()
    for t in query_tokens(q):
        if len(t) < 4:
            continue
        for r in RANK_WORDS:
            if t.startswith(r[:5]) or r.startswith(t[:5]):
                out.add(t)
                break
    return out


HDR_RANK_RE = re.compile(r"[(\[]\s*\d+\s*[)\]]")


def w_hit(word, s):
    """Совпадение слова без учёта склонения (рядового ~ Рядовой, шныря ~ Шнырь)."""
    s = s.lower().replace("ё", "е")
    w = word.lower().replace("ё", "е")
    for cand in (w, w[:-1], w[:-2]):
        if len(cand) >= 4 and cand in s:
            return True
    return False


def extract_rank_block(text, rank_a, rank_b):
    """Вырезает из статьи блок «Звание A ➔ Звание B» с требованиями."""
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    for i, ln in enumerate(lines):
        if HDR_RANK_RE.search(ln) and w_hit(rank_a, ln) and w_hit(rank_b, ln):
            block = [ln]
            for j in range(i + 1, len(lines)):
                if HDR_RANK_RE.search(lines[j]):
                    break
                block.append(lines[j])
            return "\n".join(block)
    return None


BULLET_RE = re.compile(r"^(?:▹|•|·|▪|⦿|✦|[-\u2013\u2014*])\s*")
ZWSP = "\u200b"


def format_rank_lines(lines, limit=800):
    """Форматирует строки статьи: каждый пункт — отдельной строкой, с маркером."""
    out, used = [], 0
    for ln in lines:
        ln = ln.strip().replace(ZWSP, "").strip()
        if not ln:
            continue
        if HDR_RANK_RE.search(ln) and out:
            out.append("")
        if BULLET_RE.match(ln):
            ln = "• " + BULLET_RE.sub("", ln)
        if out and used + len(ln) > limit:
            out.append("…")
            break
        out.append(ln)
        used += len(ln)
    return "\n".join(out)


def render_chunk_lines(c, limit=650, skip_intro=False):
    """Пункты фрагмента отдельными строками (вместо слипшегося текста)."""
    lines = list(c.get("lines") or [])
    if not lines:
        return trim(c["text"], limit)
    if skip_intro:
        for i, ln in enumerate(lines):
            if HDR_RANK_RE.search(ln.replace(ZWSP, "")):
                lines = lines[i:]
                break
    return format_rank_lines(lines, limit)


# --- Ответ списком организаций на вопросы «какие существуют … организации» ---
LIST_Q_RE = re.compile(r"\bкакие\b|\bсписок\b|\bперечисли\b|\bкакие\s+есть\b", re.I)
EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2190-\u21FF\u2600-\u27BF\uFE0F]")


def org_name_of(title):
    """Название организации из заголовка статьи: «Правительство — …» → «Правительство»."""
    name = title.split(" — ")[0].split(" - ")[0].split(" // ")[0]
    name = re.sub(r"^\s*(?:ИНФОРМАЦИЯ|ВАЖНО|ОТКРЫТО|ЗАКРЫТО)\s+", "", name, flags=re.I)
    name = EMOJI_RE.sub("", name.replace(ZWSP, ""))
    return re.sub(r"\s+", " ", name).strip()


def suggest_by_title(q, top=3):
    """Разделы с наиболее похожими названиями — для честного «не нашла, но см. тут»."""
    tokens = tokenize(q)
    out = []
    for di, d in enumerate(KB.docs):
        tt = set(tokenize(d["title"]))
        sc = sum(1 for t in tokens if token_in(t, tt))
        if sc:
            out.append((sc, di))
    out.sort(key=lambda x: (-x[0], x[1]))
    return [(KB.docs[di]["title"], di) for _s, di in out[:top]]


def collect_org_names(pred):
    """Названия организаций в порядке следования статей, без дубликатов."""
    seen, out = set(), []
    for d in KB.docs:
        if d.get("category") == "server1_orgs" and pred(d["title"]):
            n = org_name_of(d["title"])
            key = re.sub(r"[«»\"'“”]", "", n.lower())
            if n and key not in seen:
                seen.add(key)
                out.append(n)
    return out


def org_list_answer(q):
    """Собирает список организаций по вопросу «какие существуют … организации»."""
    ql = q.lower().replace(ZWSP, "")
    if not (LIST_Q_RE.search(ql) and re.search(r"организац", ql)):
        return None
    gov = re.search(r"государственн|\bгос\b|\bгос\.", ql)
    ill = re.search(r"нелегаль|\bопг\b|криминал|бандит|\bбанд\b", ql)
    if not (gov or ill):
        gov = ill = True
    sections = []
    if gov:
        names = collect_org_names(
            lambda t: not re.search(r"\bОПГ\b|Система повышения", t, re.I))
        if names:
            sections.append("🏛 Государственные организации:\n" +
                            "\n".join("• " + n for n in names))
    if ill:
        names = collect_org_names(lambda t: re.search(r"\bОПГ\b", t, re.I))
        if names:
            sections.append("🕶 Нелегальные организации:\n" +
                            "\n".join("• " + n for n in names))
    if not sections:
        return None
    tail_txt = ("Подробности по любой из них: спроси про организацию по имени — "
                "например, «что такое ОПГ Оффники» или «система повышения в МЧС».")
    return "\n\n".join(sections) + "\n\n" + tail_txt


NAV_Q_RE = re.compile(r"\b(?:как\s+(?:дойти|доехать|добраться|попасть|найти)"
                      r"|где\s+(?:находится|находятся)|куда\s+(?:идти|ехать))\b", re.I)


NAV_VERBS = {"дойт", "дой", "доех", "доеха", "добра", "добрат", "попас", "попад",
             "находи", "наход", "найт", "идт", "еха", "карт"}


def nav_answer(q):
    """Вопросы-навигация («как дойти до шахты») — секция GPS-статьи про нужное место."""
    ql = q.replace(ZWSP, "")
    if not NAV_Q_RE.search(ql):
        return None
    cands = [d for d in KB.docs if re.search(r"мини-карта|GPS", d["title"], re.I)]
    cands += [d for d in KB.docs
              if re.search(r"система навигации", d["title"], re.I) and d not in cands]
    # приоритет — статья, в которой есть секции «[9] Работы для новичков» и т.п.
    doc = next((d for d in cands
                if any(re.match(r"^\s*\[\d+\]", ln) for ln in d["text"].split("\n"))), None)
    if not doc and cands:
        doc = cands[0]
    if not doc:
        return None
    lines = doc["text"].split("\n")
    qt = sorted([t for t in tokenize(q) if len(t) >= 3 and t not in NAV_VERBS],
                key=lambda t: KB.idf.get(t, 1.0), reverse=True)
    hit = None
    for t in qt:
        for i, ln in enumerate(lines):
            if t in set(tokenize(ln)):
                hit = i
                break
        if hit is not None:
            break
    if hit is None:
        body = format_rank_lines(lines, limit=700)
        return "\n".join([
            f"📍 {doc['title']}",
            body,
            "Конкретное место: открой карту → иконка навигатора справа внизу → выбери локацию — на карте появится метка.",
            f"Источник: {doc['url']}"])
    start = hit
    for j in range(hit, -1, -1):
        if re.match(r"^\s*\[\d+\]", lines[j]):
            start = j
            break
    else:
        start = max(0, hit - 1)
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if re.match(r"^\s*\[\d+\]", lines[j]):
            end = j
            break
    section = "\n".join(lines[start:end]).strip()
    return "\n".join([
        f"📍 {doc['title']}",
        "Это место есть в GPS-навигаторе:",
        section,
        "",
        "Как добраться: открой карту → иконка навигатора справа внизу → выбери место — на карте появится метка, двигайся по ней.",
        f"Источник: {doc['url']}"])


CLAUSE_HEAD = re.compile(r"^\d+(?:\.\d+)+\.?$")
RULE_HEAD = re.compile(r"^\d+(?:\.\d+)*\.?\s")
ARTICLE_HEAD = re.compile(r"^Статья\s+\d+", re.I)


def parse_refs(q):
    """Номера пунктов («1.2», «пункт 3.7», «пункт 2») и статей («статья 2») из запроса."""
    q = re.sub(r"(\d),(\d)", r"\1.\2", q)
    nums = re.findall(r"\b\d+(?:\.\d+)+\b", q)
    m = re.search(r"\b(?:пункт|пункте|пунктов|пункты|раздел|разделе|глав[аыу])\s*(?:№\s*)?(\d+(?:\.\d+)*)\b",
                  q, re.I)
    if m:
        nums.append(m.group(1))
    m = re.search(r"\b(?:ук|коап|фп|устав|уставе)\s+(?:№\s*)?(\d+(?:\.\d+)*)\b", q, re.I)
    if m:
        nums.append(m.group(1))
    arts = re.findall(r"\b(?:ст|статья|статьи)\s*\.?\s*(\d+)\b", q, re.I)
    return sorted(set(nums), key=lambda x: (-len(x), x)), sorted({int(a) for a in arts})


SECTION_RE = re.compile(
    r"^\s*(?:уголовн\w*\s*кодекс|кодекс\s+об\s+административ\w*|федеральн\w*\s*постановлен\w*|"
    r"ук\s*рф\b|ук\b|коап\b|крап\b|фп\b)", re.I)


def _code_of(hdr_line):
    l = hdr_line.lower()
    if "административ" in l or "коап" in l or "крап" in l:
        return "коап"
    if "федерал" in l or "постановлен" in l:
        return "фп"
    return "ук"


def _section_starts(lines):
    """Позиции разделов УК/КОАП/ФП внутри сводного текста законодательства."""
    starts = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        low = s.lower()
        if len(s) <= 64 and (SECTION_RE.match(s) or low.startswith(("ук ", "укрф", "коап", "крап", "фп"))):
            starts.append((i, _code_of(s)))
    return starts


def extract_clauses(text, nums, arts, code=None):
    """Ищет в тексте статьи конкретные пункты (1.2) и статьи («Статья 2»).
    code: если в вопросе назван конкретный код (ук/коап/фп), в сводных текстах
    берём только совпадения из его раздела — иначе «КОАП 1.3» отвечал УК-шным пунктом."""
    lines = text.split("\n")
    secs = _section_starts(lines) if code else []

    def _sec_ok(i):
        if not secs:
            return True
        cur = None
        for si, s_code in secs:
            if si <= i:
                cur = s_code
            else:
                break
        return cur == code
    out = []
    for num in nums:
        head = num + "."
        if "." not in num:
            # глава: все подпункты 2.1, 2.2, ...
            chapter = []
            hdr = None
            for i, ln in enumerate(lines):
                s = ln.strip()
                if not s:
                    continue
                if ARTICLE_HEAD.match(s):
                    hdr = s
                    continue
                if not s.startswith(head):
                    continue
                if code and not _sec_ok(i):
                    continue
                block = [ln]
                j = i + 1
                while j < len(lines):
                    s2 = lines[j].strip()
                    if s2 and (CLAUSE_HEAD.match(s2) or RULE_HEAD.match(s2) or ARTICLE_HEAD.match(s2) or SECTION_RE.match(s2)):
                        break
                    block.append(lines[j])
                    j += 1
                body = " ".join(x.strip() for x in block).strip()
                full = CLAUSE_HEAD.match(s) or RULE_HEAD.match(s)
                if full:
                    n_full = full.group(0).strip().rstrip(".")
                    if body.startswith(n_full + "."):
                        body = body[len(n_full) + 1:].strip()
                    elif body.startswith(n_full):
                        body = body[len(n_full):].strip()
                # номер пункта — только сам номер, иначе текст строки дублировался
                sub_num = (full.group(0).strip().rstrip(".") if full
                           else (s.split()[0].rstrip(".") if s.split() else s.rstrip(".")))
                chapter.append((hdr, sub_num, body))
            if chapter:
                parts = []
                dotted = [c for c in chapter if re.match(r"^\d+\.\d+", c[1])]
                if dotted:
                    chapter = dotted
                if chapter[0][0]:
                    parts.append(chapter[0][0])
                for _hdr, sub_num, body in chapter[:12]:
                    parts.append(f"▪ {sub_num}. {trim(body, 300)}")
                if len(chapter) > 12:
                    parts.append(f"… всего в главе {len(chapter)} пунктов")
                out.append(("глава", num, "\n".join(parts)))
            continue
        for i, ln in enumerate(lines):
            s = ln.strip()
            if not (s.startswith(head) or s.startswith(num + " ")):
                continue
            if code and not _sec_ok(i):
                continue
            block = [ln]
            j = i + 1
            while j < len(lines):
                s2 = lines[j].strip()
                if s2 and (CLAUSE_HEAD.match(s2) or RULE_HEAD.match(s2) or ARTICLE_HEAD.match(s2) or SECTION_RE.match(s2)):
                    break
                block.append(lines[j])
                j += 1
            body = " ".join(x.strip() for x in block).strip()
            fm = CLAUSE_HEAD.match(s) or RULE_HEAD.match(s)
            if fm:
                n_full = fm.group(0).strip().rstrip(".")
                for pref in (n_full + ".", n_full):
                    if body.startswith(pref):
                        body = body[len(pref):].strip()
                        break
            elif body.startswith(head):
                body = body[len(head):].strip()
            out.append(("пункт", num, body))
            break
    for an in arts:
        for i, ln in enumerate(lines):
            if re.match(rf"^Статья\s+{an}\b", ln.strip(), re.I) and (not code or _sec_ok(i)):
                block = [ln]
                j = i + 1
                while j < len(lines):
                    if ARTICLE_HEAD.match(lines[j].strip()) or SECTION_RE.match(lines[j].strip()):
                        break
                    block.append(lines[j])
                    j += 1
                body = "\n".join(x.strip() for x in block).strip()
                out.append(("статья", str(an), body[:1600]))
                break
    return out


Q_WORDS = {"где", "как", "что", "кто", "когда", "почему", "зачем", "какой",
           "какая", "какое", "какие", "сколько", "можно", "ли", "это", "надо"}


def qa_section(q, limit=600):
    """Если вопрос дословно совпадает с заголовком-вопросом внутри статьи
    («Где прокачать скиллы?») — отвечаем блоком текста сразу после этого
    заголовка. Это точнее общего поиска, который может отрезать нужную часть.
    """
    qt = [t for t in tokenize(q) if t not in Q_WORDS and len(t) >= 3]
    if len(qt) < 2:
        return None
    qset = set(qt)
    best = None
    for d in KB.docs:
        lines = d["text"].split("\n")
        for i, ln in enumerate(lines):
            st = ln.strip()
            if not (st.endswith("?") and len(st) <= 70):
                continue
            tt = set(t for t in tokenize(st) if t not in Q_WORDS)
            if not tt or len(tt) > 7:
                continue
            if not all(any(token_in(t, {h}) for h in tt) for t in qt):
                continue
            if len(tt - qset) > 1:
                continue
            best = (d, i)
            break
        if best:
            break
    if not best:
        return None
    d, i = best
    block = []
    for ln in d["text"].split("\n")[i + 1:]:
        st = ln.strip()
        if st.endswith("?") and len(st) <= 70:
            break
        block.append(ln)
    body = " ".join(x.strip() for x in block if x.strip())
    if not body:
        return None
    body = re.sub(r"\[(https?://[^\]\s)]+)\]", "", body)
    body = re.sub(r"\((https?://[^\)\s]+)\)", "", body)
    body = re.sub(r"\[([^\[\]\s]{1,30})\]", r"\1", body)
    body = re.sub(r"\s+([.,;:!?])", r"\1", body)
    body = re.sub(r"  +", " ", body)
    if len(body) > limit:
        body = body[:limit].rsplit(" ", 1)[0] + "…"
    return (f"📖 {d['category_title']} — {d['title']}\n\n{body}\n\n"
            f"Источник: {d['url']}")


def answer_for(q):
    """Чистая функция: возвращает (текст, доп_кнопки) или None, если не нашла."""
    # 1) прямое определение термина (МГ, ПГ, ООС, деморган и т. п.)
    gkey = glossary_lookup(q)
    if gkey:
        ab, full, defin = GLOSSARY[gkey]
        lines = [f"📖 {ab} ({full}) — {defin}"]
        try:
            res = [r for r in KB.search(gkey)
                   if r["chunk"]["doc_index"] != GLOSSARY_DOC_INDEX]
            if res:
                c = res[0]["chunk"]
                snippet = relevant_extract(c["text"], query_tokens(gkey), limit=350) or trim(c["text"], 350)
                lines += ["", "Связанное правило:",
                          f"🔹 {c['category_title']} — {c['title']}",
                          snippet,
                          f"Источник: {c['url']}"]
        except Exception:
            pass
        lines.append("")
        lines.append(f"Источник: {KB.docs[GLOSSARY_DOC_INDEX]['url']}")
        return "\n".join(lines), None

    # номер сервера в вопросе («система повышения в мчс сервера 5», «в полиции #5»)
    srv_m = re.search(r"(?:сервер[а-яё]*\s*)[#№]?\s*(\d{1,2})\b|[#№]\s*(\d{1,2})\b", q.lower())
    srv_num = None
    if srv_m:
        try:
            cand = int(srv_m.group(1) or srv_m.group(2))
            if 1 <= cand <= 34:
                srv_num = cand
        except ValueError:
            pass
    # сервер не назван — приоритет статьям Сервера #1 (правила организаций
    # на всех серверах совпадают, отвечать случайным сервером было неверно)
    srv_prefer = srv_num if srv_num else 1

    # 2) запрос с номером пункта/статьи («УК пункт 1.2», «статья 3»)
    nums, arts = parse_refs(q)
    if nums or arts:
        rest = re.sub(r"\b(?:пункт|пункте|пунктов|пункты|раздел|разделе|глав\w*|абзац|статья|статьи|статье|статью|ст)\b",
                      " ", normalize(q), flags=re.I)
        rest = re.sub(r"\d+(?:\.\d+)*", " ", rest)
        rest_q = " ".join(w for w in rest.split() if w not in STOPWORDS and len(w) >= 2)
        cands, titled = [], False
        codes = {mm.group(1) for mm in re.finditer(r"\b(ук|коап|фп)\b", q.lower())}
        the_code = next(iter(codes)) if len(codes) == 1 else None
        if rest_q:
            tokens = tokenize(rest_q)
            scored = []
            for di, d0 in enumerate(KB.docs):
                tt = set(tokenize(d0["title"]))
                sc = sum(2 for t in tokens if token_in(t, tt))
                if sc:
                    scored.append((sc, di))

            def _srv_pen(di):
                cm = re.match(r"server(\d+)_orgs", KB.docs[di]["category"])
                return 1 if cm and int(cm.group(1)) != srv_prefer else 0

            scored.sort(key=lambda x: (-x[0], _srv_pen(x[1]), x[1]))
            if scored:
                titled = True
                # «коап 1.3» — сначала документы именно этого кода (УК/КОАП/ФП),
                # сводное «Законодательство УК, КОАП и ФП» — запасной вариант
                spec, other = [], []
                for _s, di in scored:
                    tl = KB.docs[di]["title"].lower()
                    if the_code and the_code in tl and not any(
                            c in tl for c in ("ук", "коап", "фп") if c != the_code):
                        spec.append(KB.docs[di])
                    else:
                        other.append(KB.docs[di])
                cands = (spec + other)[:4]
        if not cands:
            ri = route_doc(q)
            if ri is not None:
                cands.append(KB.docs[ri])
            for r0 in KB.search(q, top_k=4):
                d0 = KB.docs[r0["chunk"]["doc_index"]]
                if d0 not in cands:
                    cands.append(d0)
        if not cands:
            cands = [d for d in KB.docs if "УК РФ" in d["title"]]
        found_any = False
        for d0 in cands[:4]:
            if found_any:
                break
            found = extract_clauses(d0["text"], nums, arts, code=the_code)
            if not found:
                continue
            found_any = True
            lines = [f"📖 {d0['title']}", ""]
            for kind, num, body in found[:3]:
                if kind == "статья":
                    lines.append(body)
                elif kind == "глава":
                    lines.append(f"Пункты {num}.x:")
                    lines.append(body)
                else:
                    lines.append(f"Пункт {num}: {body}")
            lines += ["", f"Источник: {d0['url']}",
                      "Нужен соседний пункт — напиши его номер, например «УК 1.3»."]
            return "\n".join(lines), menu_btn()
        if not found_any and rest_q and titled:
            d0 = cands[0]
            di0 = KB.docs.index(d0)
            heads = []
            for ln in d0["text"].split("\n"):
                s = ln.strip()
                if CLAUSE_HEAD.match(s):
                    n = s.rstrip(".")
                elif RULE_HEAD.match(s):
                    n = RULE_HEAD.match(s).group(0).strip().rstrip(".")
                else:
                    continue
                if n not in heads:
                    heads.append(n)
            groups = {}
            for n in heads:
                groups.setdefault(n.split(".")[0], []).append(n)
            if groups:
                avail = ", ".join(
                    f"{g} ({', '.join(v[:3])}{'…' if len(v) > 3 else ''})"
                    for g, v in list(groups.items())[:8])
                txt = (f"📖 {d0['title']}\n\n"
                       f"Пункта {', '.join(nums)} здесь нет.\n"
                       f"Есть главы: {avail}\n\n"
                       f"Напиши точный номер, например «{rest_q} {list(groups)[0]}.1».")
                kb_btn = menu_btn()
                kb_btn.add(types.InlineKeyboardButton("📖 Открыть статью целиком", callback_data=f"art:{di0}"))
                return txt, kb_btn

        # не нашлось в кандидатах — ищем по всей базе
        hits = []
        for d0 in KB.docs:
            for kind, num, body in extract_clauses(d0["text"], nums, arts, code=the_code):
                hits.append((d0, kind, num, body))
        uniq = []
        for d0, kind, num, body in hits:
            if all(u[3] != body for u in uniq):
                uniq.append((d0, kind, num, body))
        if len(uniq) == 1:
            d0, kind, num, body = uniq[0]
            label = f"Статья {num}" if kind == "статья" else f"Пункт {num}"
            return (f"📖 {d0['title']}\n\n{label}: {body}\n\n"
                    f"Источник: {d0['url']}"), menu_btn()
        if len(uniq) > 1:
            where = "; ".join(d0["title"] for d0, *_ in uniq[:3])
            if nums:
                return (f"Пункт {', '.join(nums)} есть в нескольких документах: "
                        f"{where}. Уточни, какой документ нужен — например «Общие правила {nums[0]}»."), menu_btn()
            return (f"Статья {', '.join(str(a) for a in arts)} есть в нескольких документах: "
                    f"{where}. Уточни, из какого кодекса — например «УК статья {arts[0]}»."), menu_btn()
        if arts:
            return ("Уточни, из какого документа статья — например "
                    "«УК статья 3» или «Устав полиции статья 5»."), menu_btn()

    # 3) маршрутизация жалоб
    ri = route_doc(q)
    if ri is not None:
        d = KB.docs[ri]
        chunk = next((c for c in KB.chunks if c["doc_index"] == ri), None)
        body = relevant_extract(chunk["text"], query_tokens(q), limit=550) if chunk else None
        body = body or trim((chunk["text"] if chunk else d["text"]), 550)
        kb_btn = menu_btn()
        head = "📩" if d["category"] == "complaints" else "📖"
        return f"{head} {d['category_title']} — {d['title']}\n\n{body}\n\nИсточник: {d['url']}", kb_btn

    # 4) поиск по базе — с приоритетом организации, если она упомянута
    org = detect_org(q)
    if org and DEFINITION_RE.search(q):
        # «что такое мороз у ОПГ» — про мороз, а не про лестницу ОПГ
        core = [t for t in tokenize(q) if len(t) >= 4 and t not in
                ("криминал", "банда", "гетто", "нелега", "организ")]
        if core:
            org = None
    org_titles = [org]
    if org and org != "нелегальных структур" and any(
            k in org.lower() for k in ("оффник", "кавказ", "тамбов")):
        org_titles.append("нелегальных структур")
    # «обязанности лидера ОПГ» — про лидеров вообще; статьи «Правила и обязанности
    # лидеров» не содержат слов «нелегальных структур», поэтому фильтр снимаем
    if org == "нелегальных структур":
        org_titles = None
    # «что такое мороз у ОПГ», «что такое ПТС в полиции» — ищем суть без уточнения
    q_eff = re.sub(
        r"\s+(?:у|в)\s+(?:опг|армии|полиции|мчс|сгб|гтрк|правительстве|больнице|"
        r"оффники|кавказск\w*|тамбовс?к\w*|нелегальн\w*|организации)\b\s*$",
        "", q, flags=re.I)
    attempts = []
    if org:
        attempts.append(("org", srv_num if srv_num else 1))
        if srv_num:
            attempts.append(("org", 1))
        attempts.append((None, 1))
    elif srv_num:
        attempts = [(None, srv_num), (None, 1)]
    else:
        attempts = [(None, 1)]
    results = []
    for _ot, _pref in attempts:
        _kw = {}
        if _ot:
            _kw["org_titles"] = org_titles
        if _pref is not None:
            _kw["srv_prefer"] = _pref
            _kw["srv_strict"] = bool(srv_num)
        if org is None:
            _kw["punish_orgs"] = True
        results = KB.search(q_eff, **_kw)
        if results:
            break
    if not results:
        lst = org_list_answer(q)
        if lst:
            return lst, menu_btn()
        nav = nav_answer(q)
        if nav:
            return nav, menu_btn()
        qa = qa_section(q)
        if qa:
            return qa, menu_btn()
        sug = suggest_by_title(q)
        if sug:
            lines = ["В правилах прямого ответа не нашла — возможно, это в одном из разделов:"]
            btn = menu_btn()
            for t, di in sug:
                lines.append("• " + t)
                btn.add(types.InlineKeyboardButton("📖 " + clip(t, 40),
                                                   callback_data=f"art:{di}"))
            lines.append("")
            lines.append("Если не угадали — сформулируй вопрос иначе, напиши /rep или на форум: forum.matrp.ru.")
            return "\n".join(lines), btn
        return None, None
    best = results[0]["score"]
    c = results[0]["chunk"]
    # вопрос «какие существуют … организации» — отвечаем собранным из базы списком
    lst = org_list_answer(q)
    if lst:
        return lst, menu_btn()
    nav = nav_answer(q)
    if nav:
        return nav, menu_btn()
    qa = qa_section(q)
    if qa:
        return qa, menu_btn()
    # «кто руководитель …» — прямой выбор статьи о руководстве организации:
    # обычный поиск часто выигрывает попутная статья (рации, устав и т. п.)
    if org and re.search(r"руководител|руководств|начальник|возглавл", q.lower()):
        # org — это название организации из ORG_DOCS («СГБ», «МЧС», …)
        label = org
        lead = []
        for d in KB.docs:
            if not re.search("руководств|руководя", d["title"], re.I):
                continue
            # название организации в заголовке или в начале текста
            # (по основе: «Правительств…», «Полиций…» и т. п.)
            lbl = label.lower()
            lbl = lbl if len(lbl) <= 5 else lbl[:-1]
            if lbl in d["title"].lower() or lbl in d["text"][:400].lower():
                lead.append(d)

        def _srv_of(dd):
            mm = re.match(r"server(\d+)_orgs", dd["category"])
            return int(mm.group(1)) if mm else None

        lead.sort(key=lambda d: (0 if _srv_of(d) == srv_prefer else 1,
                                 _srv_of(d) if _srv_of(d) is not None else 99))
        if lead:
            d0 = lead[0]
            sdoc = _srv_of(d0)
            note = ""
            if sdoc != srv_prefer:
                note = (f"\n\n⚠️ Списка руководства {label} для сервера #{srv_prefer} в базе нет — "
                        f"показываю состав сервера #{sdoc}. На каждом сервере руководство своё; "
                        f"актуальный состав лучше смотреть в теме организации на форуме.")
            body = re.sub(r"\[([^\[\]\s]{1,30})\]", r"\1", d0["text"])
            body = re.sub(r"\s+([.,;:!?])", r"\1", body)
            body = re.sub(r"  +", " ", body)
            return (f"🔹 {d0['category_title']} — {d0['title']}"
                    f"{note}\n\n{trim(body, 1200)}\n\nИсточник: {d0['url']}",
                    menu_btn())

    rmatch = re.search(r"\bс\s+([а-яё]+)\s+на\s+([а-яё]+)", q, re.I)
    rank_block_txt = None
    if org and rmatch:
        rank_block_txt = extract_rank_block(KB.docs[c["doc_index"]]["text"],
                                            rmatch.group(1), rmatch.group(2))
    if rank_block_txt:
        body = format_rank_lines(rank_block_txt.split("\n"))
        lines = [f"🔹 {c['category_title']} — {c['title']}",
                 f"Повышение «{rmatch.group(1)} → {rmatch.group(2)}»:",
                 body,
                 f"Источник: {c['url']}"]
    else:
        snippet = render_chunk_lines(c, limit=450, skip_intro=True) \
            if org else relevant_extract(c["text"], query_tokens(q_eff), limit=450,
                                         boost=rank_boost_tokens(q_eff) or None)
        snippet = snippet or trim(c["text"], 450)
        lines = [f"🔹 {c['category_title']} — {c['title']}",
                 snippet,
                 f"Источник: {c['url']}"]
    kb_btn = menu_btn()
    if org:
        # вопрос про конкретную организацию: добавляем продолжение её системы повышения
        same_doc = [r for r in results[1:] if r["chunk"]["doc_index"] == c["doc_index"]]
        if same_doc and not rank_block_txt:
            c2 = same_doc[0]["chunk"]
            part2 = render_chunk_lines(c2, limit=550, skip_intro=True)
            if part2 and part2 not in snippet:
                lines.append("")
                lines.append(f"🔹 {c2['title']} (продолжение)")
                lines.append(part2)
                lines.append(f"Источник: {c2['url']}")
        kb_btn.add(types.InlineKeyboardButton("📖 Открыть статью целиком",
                                              callback_data=f"art:{c['doc_index']}"))
    else:
        extra = [r for r in results[1:]
                 if r["score"] >= best * 0.35 and r["chunk"]["title"] != c["title"]][:2]
        for r in extra:
            rc = r["chunk"]
            kb_btn.add(types.InlineKeyboardButton("→ " + clip(rc["title"], 40),
                                                  callback_data=f"art:{rc['doc_index']}"))
    matched_now = [t for t in query_tokens(q) if token_in(t, c["tokset"])]
    if len(matched_now) < 2:
        lines.append("")
        lines.append("Если это не то, что нужно — переформулируй вопрос или напиши /rep.")
    return "\n\n".join(lines), kb_btn


# ==== Заявки (мастер заполнения) ====

APPS_CHANNEL_ID = os.environ.get("APPS_CHANNEL_ID", "").strip()
UPLOAD_TIMEOUT = int(os.environ.get("UPLOAD_TIMEOUT", "60"))
APPLY_STATE = {}  # chat_id -> состояние мастера заявок
import threading
PHOTO_LOCK = threading.RLock()  # фото по одному; RLock — потому что on_photo держит замок и вызывает _accept_photo, который берёт его же (без RLock — дедлок и «бот встал»)


# --- черновик заявки сохраняется в репозиторий (state/), чтобы перезапуск не стирал прогресс ---
def _gh_cfg():
    return (os.environ.get("GH_TOKEN", "").strip(),
            os.environ.get("GITHUB_REPOSITORY", "").strip())


_LOG_WRITE_LOCK = threading.Lock()  # журналы пишет один поток за раз: без этого гонка теряла записи


def _log_async(event, **fields):
    """Диагностика: пишем событие в state/_log.txt (в фоне, бот не ждёт)."""
    def _run():
        try:
            import base64
            with _LOG_WRITE_LOCK:
                tok, repo = _gh_cfg()
                if not (tok and repo):
                    return
                branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
                path = "state/_log.txt"
                api = "https://api.github.com/repos/" + repo + "/contents/"
                for _ in range(4):
                    try:
                        meta = None
                        try:
                            r = urllib.request.urlopen(urllib.request.Request(
                                api + path + "?ref=" + branch,
                                headers={"Authorization": "Bearer " + tok,
                                         "User-Agent": "matrp-assistant"}), timeout=20)
                            meta = json.loads(r.read(65536).decode())
                        except Exception as e:
                            if getattr(e, "code", None) != 404:
                                raise
                        existing = ""
                        if meta and meta.get("content"):
                            existing = base64.b64decode(meta["content"]).decode("utf-8", "replace")
                        line = (time.strftime("%Y-%m-%d %H:%M:%S") + " " + event +
                                (" " + json.dumps(fields, ensure_ascii=False) if fields else "") + "\n")
                        content = (existing + line)[-4000:]
                        data = {"message": "diag log", "branch": branch,
                                "content": base64.b64encode(content.encode("utf-8")).decode()}
                        if meta and meta.get("sha"):
                            data["sha"] = meta["sha"]
                        urllib.request.urlopen(urllib.request.Request(
                            api + path, method="PUT",
                            headers={"Authorization": "Bearer " + tok,
                                     "User-Agent": "matrp-assistant"},
                            data=json.dumps(data).encode("utf-8")), timeout=45).read(256)
                        return
                    except Exception:
                        time.sleep(2)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()


def _log_errors(fn):
    """Обёртка: если обработчик упал — пишем трассировку в журнал и отвечаем пользователю."""
    def wrapper(message, *a, **k):
        try:
            return fn(message, *a, **k)
        except Exception:
            import traceback
            try:
                _log_async("handler_error", fn=fn.__name__,
                           err=traceback.format_exc()[-1200:])
            except Exception:
                pass
            try:
                bot.send_message(message.chat.id,
                                 "⚠️ Произошла внутренняя ошибка при обработке — я записал её в журнал и продолжаю работать.")
            except Exception:
                pass
    return wrapper

def save_state_async(chat_id):
    st = APPLY_STATE.get(chat_id)
    if not st:
        return
    def _run():
        import base64
        tok, repo = _gh_cfg()
        if not (tok and repo):
            return
        branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
        url = f"https://api.github.com/repos/{repo}/contents/state/{chat_id}.json"
        for attempt in range(4):
            try:
                meta = None
                try:
                    r = urllib.request.urlopen(urllib.request.Request(
                        url + "?ref=" + branch,
                        headers={"Authorization": f"Bearer {tok}",
                                 "User-Agent": "matrp-assistant"}), timeout=20)
                    meta = json.loads(r.read(65536).decode())
                except Exception as e:
                    if getattr(e, "code", None) != 404:
                        raise
                body = json.dumps(st, ensure_ascii=False, default=str).encode("utf-8")
                data = {"message": "Черновик заявки",
                        "content": base64.b64encode(body).decode(),
                        "branch": branch}
                if meta and meta.get("sha"):
                    data["sha"] = meta["sha"]
                req = urllib.request.Request(url, method="PUT",
                    headers={"Authorization": f"Bearer {tok}",
                             "Accept": "application/vnd.github+json",
                             "User-Agent": "matrp-assistant"},
                    data=json.dumps(data).encode("utf-8"))
                with urllib.request.urlopen(req, timeout=45) as resp:
                    resp.read(1024)
                _log_async("state_saved", step=st.get("step"), waiting=st.get("waiting"),
                           photos=len(st.get("photo_fids") or []))
                return
            except Exception as e:
                _log_async("state_save_fail", attempt=attempt, err=repr(e)[:180])
                time.sleep(3)
    threading.Thread(target=_run, daemon=True).start()

def delete_state_async(chat_id):
    def _run():
        try:
            import base64 as _b
            tok, repo = _gh_cfg()
            if not (tok and repo):
                return
            branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
            url = f"https://api.github.com/repos/{repo}/contents/state/{chat_id}.json"
            r = urllib.request.urlopen(urllib.request.Request(url, headers={
                "Authorization": f"Bearer {tok}", "User-Agent": "matrp-assistant"}), timeout=20)
            meta = json.loads(r.read(65536).decode())
            sha = meta.get("sha")
            if not sha:
                return
            req = urllib.request.Request(url, method="DELETE",
                headers={"Authorization": f"Bearer {tok}",
                         "Accept": "application/vnd.github+json",
                         "User-Agent": "matrp-assistant"},
                data=json.dumps({"message": "Заявка завершена — черновик удалён",
                                 "sha": sha, "branch": branch}).encode("utf-8"))
            with urllib.request.urlopen(req, timeout=45) as resp:
                resp.read(1024)
        except Exception as e:
            print("state delete fail:", repr(e), flush=True)
    threading.Thread(target=_run, daemon=True).start()

def load_states():
    try:
        tok, repo = _gh_cfg()
        if not (tok and repo):
            return
        branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
        r = urllib.request.urlopen(urllib.request.Request(
            f"https://api.github.com/repos/{repo}/contents/state?ref={branch}",
            headers={"Authorization": f"Bearer {tok}", "User-Agent": "matrp-assistant"}), timeout=20)
        for item in json.loads(r.read(262144).decode()):
            name = item.get("name", "")
            if not name.endswith(".json"):
                continue
            chat_id = name[:-5]
            if not chat_id.isdigit():
                continue
            try:
                rr = urllib.request.urlopen(item.get("download_url") or
                    f"https://raw.githubusercontent.com/{repo}/{branch}/state/{name}", timeout=20)
                APPLY_STATE[int(chat_id)] = json.loads(rr.read(262144).decode())
                print("восстановил черновик заявки чата", chat_id, flush=True)
                _log_async("draft_restored", chat=chat_id)
            except Exception as e:
                print("state restore fail:", name, repr(e), flush=True)
    except Exception as e:
        print("state load fail:", repr(e), flush=True)


def _esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ==== Разбор присланной формы заявки ====

FORM_LIMIT = 40
FORM_BBCODE_RE = re.compile(r"\[/?(?:CENTER|B|I|U|S|SIZE=[^\]]*|FONT=[^\]]*|COLOR=[^\]]*)\]", re.I)
FORM_NUM_RE = re.compile(r"^\s*(?:\d+[.)]\s*|\d+\.\d+[.)]?\s*|[•\-*▹✦]\s*)")
FORM_PLACEHOLDER_RE = re.compile(r"напиши|написать|впиши|укажите?|ваш ответ|ответ тут|тут|здесь|пропиши|вставь|заполнить", re.I)
FORM_SECTION_RE = re.compile(r"^(?:ic\s+|ooc\s+|rp\s+)?(информац|инфо)|^(?:ic\s+|ooc\s+)?часть\b|^(основн|дополн)|^(ooc|ic)\b\s*:?\s*$", re.I)

STANDARD_PHOTOS = [
    # (ключ для проверки дубликатов, подпись поля, подсказка, гайд, слово-ссылка)
    ("статистика", "Скриншот статистики персонажа",
     "Где найти: меню паузы → «Меню персонажа» (иконка под мини-картой). "
     "На скрине должно быть видно: твой ник, уровень и вся статистика.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614389-", "СТАТИСТИКА"),
    ("военный билет", "Скриншот военного билета",
     "Где найти: радиальное меню (иконка под мини-картой) → «Показать военный билет». "
     "Заскринь документ целиком.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614539-", "ВОЕННЫЙ БИЛЕТ"),
    ("лицензии", "Скриншот лицензий",
     "Где найти: радиальное меню (иконка под мини-картой) → «Документы» → «Лицензии». "
     "Заскринь весь список лицензий целиком.",
     "https://support.matrp.ru/", "ЛИЦЕНЗИИ"),
    ("паспорт", "Скриншот паспорта",
     "Где найти: радиальное меню (иконка под мини-картой) → «Документы» → «Паспорт». "
     "Заскринь документ целиком.",
     "https://support.matrp.ru/", "ПАСПОРТ"),
    ("история наказаний", "Скриншот истории наказаний",
     "Где найти: меню паузы → «Администрация» → «История наказаний». "
     "На скрине должен быть весь список.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614563-", "ИСТОРИЯ НАКАЗАНИЙ"),
]

PHOTO_HINTS = [
    (r"статистик|аккаунт",
     "Где найти: меню паузы → «Меню персонажа» (иконка под мини-картой). "
     "На скрине должно быть видно: твой ник, уровень и вся статистика.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614389-", "СТАТИСТИКА"),
    (r"билет",
     "Где найти: радиальное меню (иконка под мини-картой) → «Показать военный билет». "
     "Заскринь документ целиком.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614539-", "ВОЕННЫЙ БИЛЕТ"),
    (r"наказан|варн|бан",
     "Где найти: меню паузы → «Администрация» → «История наказаний». "
     "На скрине должен быть весь список.",
     "https://support.matrp.ru/hc/knowledge_base/articles/1741614563-", "ИСТОРИЯ НАКАЗАНИЙ"),
]
GENERIC_PHOTO_HINT = ("Пришли скриншот целиком, чтобы на нём читались ник и нужные данные.",
                      "https://support.matrp.ru/", "БАЗА ЗНАНИЙ")


PHOTO_WORD_RE = re.compile(
    r"скрин|фото|изображен|приложи|прикрепи|armybilet|/stats|/passport|"
    r"лиценз|паспорт", re.I)


def _classify(label):
    low = label.lower()
    if PHOTO_WORD_RE.search(low):
        return "photo", None
    if "биограф" in low:
        return "auto", "РП биография"
    if "почему" in low:
        return "auto", "ПОЧЕМУ ИМЕННО Я"
    if "улучшен" in low:
        return "auto", None
    if "возраст" in low or re.search(r"\bсколько\b.*\bлет\b", low):
        return "auto", None
    if "имя" in low and "ник" not in low:
        return "auto", None
    return "text", None


def _form_value(label, rest):
    """Если пользователь уже вписал ответ в форму — берём его, если это не заглушка."""
    v = rest.strip().strip("()").strip()
    if not v or set(v) <= set("_-. —*") or FORM_PLACEHOLDER_RE.search(v):
        return None
    return v[:400]


def parse_form(text):
    """Разобрать присланную форму: (title, [поле, ...]). None — если это не похоже на форму."""
    raw = [FORM_BBCODE_RE.sub("", l).strip() for l in (text or "").split("\n")]
    raw = [l for l in raw if l]
    if not raw:
        return None
    title, start = "Заявка", 0
    first = FORM_NUM_RE.sub("", raw[0]).strip()
    if len(first) <= 80 and re.search(r"заявк|анкет", first.lower()):
        title = first
        start = 1
    fields, seen, section = [], set(), None
    for raw_line in raw[start:]:
        clean = FORM_NUM_RE.sub("", raw_line).strip()
        if not clean or clean.startswith(("http://", "https://", "//")):
            continue
        # секция — проверяем ПЕРВЫМ делом (строки «IC ИНФОРМАЦИЯ:», «Дополнительно:»)
        sec_cand = clean.rstrip(":—-═─").strip()
        low_c = sec_cand.lower()
        if len(sec_cand) <= 45 and "скрин" not in low_c and (
                FORM_SECTION_RE.match(low_c)
                or (sec_cand.isupper() and len(sec_cand) >= 4
                    and (":" in clean or sec_cand.startswith(("—", "─", "═", "==="))))):
            section = sec_cand
            continue
        if ":" in clean and clean[0] != ":":
            label, rest = clean.split(":", 1)
        elif clean.endswith("?"):
            label, rest = clean[:-1], ""
        elif "скрин" in clean.lower() and len(clean) <= 70:
            label, rest = clean, ""
        else:
            continue
        label = label.strip()
        if len(label) < 2 or len(label) > 70 or label.lower() in seen:
            continue
        seen.add(label.lower())
        f = {"label": label, "section": section}
        ftype, spoiler = _classify(label)
        f["type"], f["spoiler"] = ftype, spoiler
        if ftype == "photo":
            help_text, url, word = GENERIC_PHOTO_HINT
            matched = False
            for pat, h, u, w in PHOTO_HINTS:
                if re.search(pat, label.lower()):
                    help_text, url, word, matched = h, u, w, True
                    break
            f["help"], f["url"], f["link_word"] = help_text, url, word
            f["photo_word"] = word if matched else _photo_word(label)
            m_url = re.search(r"https?://\S+", rest)
            if m_url:
                f["value"] = m_url.group(0)
        elif ftype == "text":
            low_l = label.lower()
            if "ник" in low_l:
                f["help"] = "Пиши игровой ник, как он выглядит на сервере (например, Ruthless_Mogul)."
            elif "уровень" in low_l:
                f["help"] = "Напиши просто число — текущий уровень персонажа."
            elif "ссылк" in low_l:
                f["help"] = "Пришли полную ссылку, которая начинается с http."
        if ftype != "photo":
            f["value"] = _form_value(label, rest)
        fields.append(f)
        if len(fields) >= FORM_LIMIT:
            break

    # Формы часто забывают про скриншоты. Если в форме их мало — добавляем
    # стандартный набор (статистика, военный билет, лицензии, паспорт,
    # история наказаний), но без дублей. Если в одном пункте перечислено
    # несколько скриншотов — разбиваем на отдельные вопросы.
    def _std_hits(label):
        low = label.lower()
        return [k for k, pat in (
            ("статистика", r"статистик|аккаунт|/menu|/stats"),
            ("военный билет", r"билет|armybilet"),
            ("лицензии", r"лиценз"),
            ("паспорт", r"паспорт"),
            ("история наказаний", r"наказан|варн|бан"),
        ) if re.search(pat, low)]

    if sum(1 for f in fields if f["type"] == "photo") < 3:
        have, drop, drop_kws = set(), set(), set()
        for idx, f in enumerate(fields):
            if f["type"] != "photo":
                continue
            hits = _std_hits(f["label"])
            if len(hits) >= 2:
                drop.add(idx)
                drop_kws.update(hits)
            else:
                have.update(hits)
        if drop:
            fields = [f for idx, f in enumerate(fields) if idx not in drop]
            have -= drop_kws
        for key, label, help_text, url, word in STANDARD_PHOTOS:
            if key not in have:
                fields.append({"label": label, "section": "Скриншоты", "type": "photo",
                               "help": help_text, "url": url, "link_word": word,
                               "photo_word": word, "value": None})

    return (title, fields, len(fields) >= FORM_LIMIT) if len(fields) >= 2 else None


import random

TRANSLIT_MAP = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х",
    "i": "и", "j": "дж", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п",
    "q": "к", "r": "р", "s": "с", "t": "т", "u": "у", "v": "в", "w": "в", "x": "кс",
    "y": "и", "z": "з",
}


def translit_name(nick):
    """Ruthless_Mogul -> Рутхлесс Могул."""
    nick = (nick or "").strip() or "Игрок"
    words, cur = [], ""
    for ch in nick:
        if ch in "_-. ":
            if cur:
                words.append(cur)
                cur = ""
        elif ch.isupper() and cur and cur[-1].islower():
            words.append(cur)
            cur = ch.lower()
        else:
            cur += ch.lower()
    if cur:
        words.append(cur)
    digraphs = {"sh": "ш", "ch": "ч", "zh": "ж", "ph": "ф", "ck": "к"}
    out = []
    for w in words:
        s = ""
        i = 0
        while i < len(w):
            pair = w[i:i + 2]
            if pair in digraphs:
                s += digraphs[pair]
                i += 2
                continue
            ch = w[i]
            if ch.isdigit():
                s += ch
            else:
                s += "й" if (ch == "y" and i == len(w) - 1) else TRANSLIT_MAP.get(ch, ch)
            i += 1
        if s:
            out.append(s[0].upper() + s[1:])
    return " ".join(out) or nick


def _extract_level(text):
    digits = "".join(ch for ch in (text or "") if ch.isdigit())
    try:
        return int(digits)
    except ValueError:
        return 5


def age_from_level(level):
    """Возраст персонажа = уровень персонажа (минимум 18)."""
    return max(18, level)


# Города мира Матрёшки RP: (имин. — для «перебрался в X», предл. — для «родился в X»)
RP_CITIES = [
    ("Батырево", "Батырево"),
    ("Лыткарино", "Лыткарино"),
    ("Никитино", "Никитино"),
    ("Южный", "Южном"),
    ("Арзамас", "Арзамасе"),
]

BIO_TEMPLATES = [
    "{name}, {age} лет. Родился в {c1_p} в обычной семье, рано начал самостоятельную жизнь и "
    "искал общество людей, которые держат слово. Перебрался в {c2}, где втянулся в местную "
    "жизнь: работа, знакомства, свои законы. Со временем поднялся до {lvl}-го уровня, освоил "
    "вождение и стрельбу, наработал связи и репутацию. Не спешу с выводами о людях, но за своих "
    "стою до конца. Хочу расти дальше и занять серьёзное место в организации.",

    "{name}, {age} лет. Вырос на окраине {c1_p} и с юности привык зарабатывать сам: подработки, "
    "дальние поездки между городами, первые серьёзные дела. Постепенно вошёл в круг людей, для "
    "которых репутация значит больше денег. Сейчас у меня {lvl}-й уровень, уверенное вождение, "
    "меткая стрельба и холодная голова в критических ситуациях. Правила этого мира знаю и "
    "уважаю, но из-под контроля не выхожу. Готов связать судьбу с командой в {c2} и расти вверх "
    "по рангам.",

    "{name}, {age} лет. Начинал с самых низов в {c1_p}: случайные заработки, случайные знакомые "
    "— и постепенное понимание того, как всё устроено в этом мире. Собственный опыт научил меня "
    "главному: держись команды, думай на шаг вперёд и не бери на себя чужих грехов. За время "
    "игры вырос до {lvl}-го уровня и наработал практические навыки: вождение, стрельба, "
    "переговоры. Недавно подался в {c2}, где хочу занять место, с которого смогу отвечать за "
    "результат, а не просто числиться в составе.",
]

WHY_TEMPLATES = [
    "Хочу занять эту должность, потому что вижу в ней реальную работу, а не статус. У меня "
    "стабильный онлайн ({online} в сутки) и {crmp} опыта в CRMP — правила проекта знаю в "
    "деталях и умею отделять РП от анти-РП. Умею держать дисциплину, вести людей за собой и "
    "решать конфликты без драмы. {dep_part} Лидер получит заместителя, на которого можно "
    "положиться и в будни, и в разгар событий.",

    "Подхожу на эту должность по делу, а не по громким словам: за плечами {crmp}, стабильные "
    "{online} онлайн в сутки, дисциплина и уважение к правилам проекта. Знаю, как строится "
    "работа организации изнутри — встречи, отчёты, контроль состава и связь с администрацией. "
    "{dep_part} Не растеряюсь в стрессовой ситуации и не брошу команду в трудный момент. Готов "
    "вкладываться в развитие организации с первого дня.",
]


def gen_bio(name, age, level):
    c1, c2 = random.sample(RP_CITIES, 2)
    return random.choice(BIO_TEMPLATES).format(name=name, age=age, lvl=level,
                                               c1_p=c1[1], c2=c2[0])


def gen_why(online, crmp, was_dep):
    dep = str(was_dep).lower().lstrip()
    dep_part = ("Есть опыт заместителя на этом проекте — знаю, как устроена эта работа изнутри."
                if dep.startswith(("да", "был")) else
                "Опыта зама на проекте у меня нет, поэтому подойду к роли со всей ответственностью.")
    return random.choice(WHY_TEMPLATES).format(online=online or "несколько часов",
                                               crmp=crmp or "опыт игры", dep_part=dep_part)


IMPROVE_POOL = [
    "объявить набор личного состава: активные собеседования и вводные тренировки для новичков",
    "составить график дежурств и патрулей, чтобы территория всегда была под присмотром",
    "ввести систему поощрений: звания, благодарности и бонусы за активность в составе",
    "проводить совместные учения с другими организациями города — обмен опытом и связями",
    "обновить устав: короткие и понятные правила без лишней бюрократии",
    "устраивать еженедельные тренинги по стрельбе и вождению для всего состава",
    "закрепить ответственных за направлениями: набор, финансы, внутренний контроль",
    "внедрить разборы РП-сценариев с обратной связью от старшего состава",
    "проводить открытые мероприятия для граждан: дни открытых дверей, конкурсы, ярмарки",
    "завести единый реестр докладов и отчётов, чтобы руководство всегда было в курсе",
    "навести порядок в учёте имущества и техники: склады, выдача по запросу, отчётность",
    "составить план развития на месяц: цели по активу состава и совместным операциям",
    "запустить наставничество: опытные члены состава прикрепляются к новичкам на первые дни",
    "создать неприкосновенный запас на складе: всё нужное на случай экстренных ситуаций",
    "ввести единый стандарт внешнего вида и поведения при исполнении обязанностей",
    "налаживать контакт с администрацией сервера по спорным ситуациям в составе",
    "разделить состав на звенья с закреплёнными задачами и старшими в каждом",
    "проводить разборы внутренних конфликтов в узком кругу, без публичных сцен",
    "собрать базу типичных ситуаций и коротких инструкций для новичков",
    "ввести еженедельные отчёты о проделанной работе от каждого звена",
]


def gen_improvements(org):
    """Улучшения для организации: от 5 (запасные на случай отказа) до 20, все разные."""
    n = random.randint(7, 12)
    items = random.sample(IMPROVE_POOL, n)
    return "\n".join(f"{i}. {s[0].upper() + s[1:]}." for i, s in enumerate(items, 1))


def _photo_word(label):
    """Слово для ссылки на скриншот: что именно бот просил («ПАСПОРТ», «АВТО»…)."""
    w = re.sub(r"скриншот[а-яё]*|скрин[а-яё]*|фото[а-яё]*", " ", label, flags=re.I)
    w = re.sub(r"[^0-9A-Za-zА-Яа-яЁё ]+", " ", w)
    words = [x for x in w.split()
             if x.lower() not in {"вашего", "ваш", "ваши", "твоего", "твой", "на", "все", "весь", "целиком"}]
    return (" ".join(words).upper() or "СКРИНШОТ")[:40]


def upload_photo_url(file_id):
    """Скачать фото у Telegram и залить на публичный хостинг картинок.
    Возвращает прямую ссылку (напр. https://.../фото.jpg) или None."""
    try:
        import requests
        r = requests.get(f"https://api.telegram.org/bot{TOKEN}/getFile",
                         params={"file_id": file_id}, timeout=20)
        r.raise_for_status()
        fp = (r.json().get("result") or {}).get("file_path") or ""
        if not fp:
            return None, "getFile: пустой путь к файлу"
        r = requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{fp}", timeout=60)
        r.raise_for_status()
        data = r.content
    except Exception as e:
        print("photo download fail:", repr(e), flush=True)
        return None, f"скачивание фото: {type(e).__name__}"
    # Сначала свой хостинг: репозиторий GitHub (папка shots/),
    # ссылка через CDN jsdelivr — работает как обычная картинка.
    gh_token = os.environ.get("GH_TOKEN", "").strip()
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    gh_branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
    if gh_token and gh_repo:
        import base64
        import urllib.request
        name = time.strftime("%Y%m%d-%H%M%S") + "-" + str(random.randint(1000, 9999)) + ".jpg"
        link = f"https://cdn.jsdelivr.net/gh/{gh_repo}@{gh_branch}/shots/{name}"
        req = urllib.request.Request(
            f"https://api.github.com/repos/{gh_repo}/contents/shots/{name}",
            method="PUT",
            headers={
                "Authorization": f"Bearer {gh_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "matrp-assistant",
            },
            data=json.dumps({
                "message": "Скриншот заявки",
                "content": base64.b64encode(data).decode(),
                "branch": gh_branch,
            }).encode("utf-8"))
        err = ""
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                resp.read(65536)
            return link, ""
        except Exception as e:
            print("github upload resp fail:", repr(e), flush=True)
            err = f"github: ответ не дождались ({type(e).__name__})"
            # коммит, скорее всего, уже прошёл — проверяем живую ссылку
            try:
                with urllib.request.urlopen(urllib.request.Request(
                        link, headers={"User-Agent": "matrp-assistant"}), timeout=20) as r2:
                    if r2.status == 200:
                        return link, ""
            except Exception as e2:
                print("cdn check fail:", repr(e2), flush=True)
                err += "; ссылку не подтвердили"
    else:
        err = "GH_TOKEN/GITHUB_REPOSITORY не заданы"
    hosts = [
        ("https://catbox.moe/user/api.php",
         {"reqtype": "fileupload"},
         {"fileToUpload": ("screenshot.jpg", data, "image/jpeg")}),
        ("https://api.pixhost.to/images",
         {},
         {"img": ("screenshot.jpg", data, "image/jpeg")}),
    ]
    for url, data_fields, files in hosts:
        try:
            resp = requests.post(url, data=data_fields, files=files,
                                 headers={"User-Agent": "Mozilla/5.0"},
                                 timeout=min(UPLOAD_TIMEOUT, 20))
            if resp.ok:
                txt = (resp.text or "").strip()
                if txt.startswith("http"):
                    return txt, err
                try:
                    j = resp.json()
                    link = (j.get("data") or {}).get("url") or j.get("directLink")
                    if link:
                        return link, err
                except Exception:
                    pass
        except Exception as e:
            print("upload host fail:", url, repr(e), flush=True)
    return None, (err or "все хостинги недоступны")


def tg_media_link(chat_id, message_id):
    """Публичная ссылка на сообщение с фото (для канала-архива)."""
    try:
        username = bot.get_chat(chat_id).username
        if username:
            return f"https://t.me/{username}/{message_id}"
    except Exception:
        pass
    cid = str(chat_id)
    if cid.startswith("-100"):
        return f"https://t.me/c/{cid[4:]}/{message_id}"
    if cid.startswith("-"):
        return f"https://t.me/c/{cid[1:]}/{message_id}"
    return f"https://t.me/{cid}/{message_id}"


def apply_start(chat_id, form=None):
    if form is None:
        APPLY_STATE[chat_id] = {"waiting": "form"}
        save_state_async(chat_id)
        bot.send_message(
            chat_id,
            "📝 Прими форму заявки: зайди в тему нужного поста/должности на форуме, "
            "скопируй список пунктов из первого сообщения и пришли его сюда.\n\n"
            "Я подстроюсь под неё: пройдусь по каждому пункту по одному, а в конце соберу "
            "готовую заявку с красивой вёрсткой.\n"
            "Если в форме уже что-то вписано — учту это, переспрашивать не буду.\n"
            "К пункту-биографии и пункту «почему именно ты» текст придумаю сам.\n\n"
            "Отменить: /cancel")
        return
    title, fields, truncated = form
    ask = [i for i, f in enumerate(fields)
           if f["type"] != "auto"
           and not (f["type"] == "photo" and str(f.get("value") or "").startswith("http"))]
    vals = {}
    APPLY_STATE[chat_id] = {"title": title, "fields": fields, "ask": ask,
                            "step": 0, "vals": vals, "org": None, "waiting": "org"}
    save_state_async(chat_id)
    intro = (f"📝 Подстроился под форму «{title}».\n\n"
             f"Пунктов в заявке: {len(fields)}, вопросов задам: {len(ask)} — пройдёмся по каждому.\n")
    if truncated:
        intro += f"⚠️ В форме больше {FORM_LIMIT} пунктов — взял первые {FORM_LIMIT}.\n"
    if any(f.get("value") for f in fields if f["type"] != "auto"):
        intro += ("ℹ️ В присланном тексте уже были вписаны ответы — я всё равно переспрошу "
                  "каждый пункт: в заявку должны попасть твои настоящие данные, а не примеры из шаблона.\n")
    intro += ("Биографию, имя, возраст, «почему именно ты» и запасные улучшения для фракции "
              "придумаю сам — эти пункты не спрашиваю.\n")
    intro += "\nОтменить: /cancel"
    bot.send_message(chat_id, intro)
    bot.send_message(
        chat_id,
        "🏠 Подготовительный вопрос: для какой организации или фракции эта заявка?\n"
        "Напиши название следующим сообщением — например: Полиция, Правительство, "
        "Армия, Городская больница, СГБ, МЧС, ГТРК «Темп» или ОПГ «Тамбовское».\n\n"
        "Отменить: /cancel")


def apply_ask(chat_id):
    st = APPLY_STATE.get(chat_id)
    if not st or st.get("waiting") == "form":
        return
    i = st["step"]
    f = st["fields"][st["ask"][i]]
    parts = [f"❓ Вопрос {i + 1} из {len(st['ask'])}", "", "<b>" + _esc(f["label"]) + ":</b>"]
    if f.get("help"):
        parts += ["", "ℹ️ " + _esc(f["help"])]
    if f.get("url"):
        parts += ["", "📖 Гайд: <a href=\"" + _esc(f["url"]) + "\">"
                  + _esc(f.get("link_word", "ПОДРОБНЕЕ")) + "</a>"]
    parts += ["", "📎 Пришли скриншот следующим сообщением (или напиши «пропустить»)."
              if f["type"] == "photo" else "✍️ Напиши ответ следующим сообщением."]
    parts += ["", "Отменить заявку: /cancel"]
    bot.send_message(chat_id, "\n".join(parts), parse_mode="HTML")


def apply_advance(chat_id):
    st = APPLY_STATE[chat_id]
    st["step"] += 1
    if st["step"] >= len(st["ask"]):
        apply_finish(chat_id)
    else:
        apply_ask(chat_id)
        save_state_async(chat_id)


def apply_push_photo(channel_id, file_id, label):
    try:
        msg = bot.send_photo(channel_id, file_id, caption="📸 " + label)
        return tg_media_link(channel_id, msg.message_id)
    except Exception as e:
        print("channel photo fail:", repr(e), flush=True)
        return None


def apply_finish(chat_id):
    st = APPLY_STATE.pop(chat_id)
    delete_state_async(chat_id)
    fields, vals, title = st["fields"], st["vals"], st["title"]

    def find(kw_list):
        for f in fields:
            low = f["label"].lower()
            if any(k in low for k in kw_list):
                return vals.get(f["label"], "")
        return ""

    nick = find(["ник"])
    level = _extract_level(find(["уровень"]))
    online = find(["онлайн"])
    crmp = find(["crmp", "крмп", "matreshka", "матрешк", "матрёшк"])
    was_dep = find(["опыт зам", "были ли", "заместител"])

    org = (st.get("org") or "").strip()
    for f in fields:
        if f["type"] != "auto":
            continue
        low = f["label"].lower()
        if "биограф" in low:
            f["value"] = gen_bio(translit_name(nick), age_from_level(level), level)
            f["spoiler"] = f.get("spoiler") or "РП биография"
        elif "почему" in low:
            f["value"] = gen_why(online, crmp, was_dep)
            f["spoiler"] = f.get("spoiler") or "ПОЧЕМУ ИМЕННО Я"
        elif "улучшен" in low:
            f["value"] = gen_improvements(org)
            f["spoiler"] = f.get("spoiler") or ("УЛУЧШЕНИЯ ДЛЯ " + org.upper() if org else "УЛУЧШЕНИЯ")
        elif "возраст" in low or re.search(r"\bсколько\b.*\bлет\b", low):
            f["value"] = str(age_from_level(level))
        elif "имя" in low and "ник" not in low:
            f["value"] = translit_name(nick)

    if not any("улучшен" in f["label"].lower() for f in fields):
        fields.append({"label": "💡 Улучшения для организации", "type": "auto",
                       "spoiler": ("УЛУЧШЕНИЯ ДЛЯ " + org.upper()) if org else "УЛУЧШЕНИЯ",
                       "value": gen_improvements(org)})

    photo_fids = []
    lines = ["📝 <b>" + _esc(title) + "</b>", ""]
    last_section = None
    for f in fields:
        if f.get("section") and f.get("section") != last_section:
            lines += ["", "━━ <b>" + _esc(f["section"]) + "</b> ━", ""]
            last_section = f["section"]
        label, val = f["label"], vals.get(f["label"]) or f.get("value") or "—"
        if f["type"] == "photo":
            if not val or val == "—" or val == "(пропущено)":
                continue
            lines.append(f"<b>📸 {_esc(label)}:</b>")
            # кликабельные ссылки в форме: <a href="...">СЛОВО</a> —
            # слово повторяет то, что бот просил (ПАСПОРТ, ЛИЦЕНЗИИ и т.д.), второй и далее — с номером
            word = f.get("photo_word") or _photo_word(label)
            links = [l for l in st.get("photo_links", {}).get(label, [])
                     if l and str(l).startswith("http")]
            if not links and str(val).startswith("http"):
                links = [val]
            if links:
                for idx, lk in enumerate(links):
                    w = word if idx == 0 else f"{word} {idx + 1}"
                    lines.append(_esc(f'<a href="{lk}">{w}</a>'))
            else:
                link = apply_push_photo(APPS_CHANNEL_ID, val, label) if APPS_CHANNEL_ID else None
                if link:
                    lines.append(_esc(link))
                else:
                    lines.append("прикреплено ниже")
                    photo_fids.append((val, label))
        elif f.get("spoiler"):
            lines.append(f"<b>{_esc(label)}:</b>")
            lines.append(f'[SPOILER="{f["spoiler"]}"]{_esc(val)}[/SPOILER]')
        else:
            lines.append(f"<b>{_esc(label)}:</b>")
            lines.append(_esc(val))
        lines.append("")
    final = "\n".join(lines).replace("\n\n\n", "\n\n")
    if len(final) > MAX_MESSAGE_LEN - 20:
        final = final[:MAX_MESSAGE_LEN - 21] + "…"
    final = "[CENTER]" + final + "[/CENTER]"
    try:
        bot.send_message(chat_id, final, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        print("final msg fail:", repr(e), flush=True)
        bot.send_message(chat_id, final[:MAX_MESSAGE_LEN])
    if photo_fids:
        try:
            media = [types.InputMediaPhoto(fid, caption=("📸 " + cap)[:1024]) for fid, cap in photo_fids]
            bot.send_media_group(chat_id, media)
        except Exception as e:
            print("send_media_group fail:", repr(e), flush=True)
            for fid, cap in photo_fids:
                try:
                    bot.send_photo(chat_id, fid, caption="📸 " + cap)
                except Exception:
                    pass
    bot.send_message(chat_id,
                     "Заявка собрана ✅ Перешли её в чат/канал, куда подаёшь заявку "
                     "(кнопка «Переслать» рядом с сообщением).\n\n"
                     "Заполнить новую: /apply")
    if APPS_CHANNEL_ID:
        try:
            bot.send_message(APPS_CHANNEL_ID, final, parse_mode="HTML", disable_web_page_preview=True)
        except Exception as e:
            print("channel final fail:", repr(e), flush=True)


@bot.message_handler(commands=["apply"])
@_log_errors
def cmd_apply(message):
    _log_async("cmd_apply", chat=message.chat.id)
    st = APPLY_STATE.get(message.chat.id)
    if st and st.get("waiting") != "form":
        bot.send_message(message.chat.id, "Заявка уже заполняется — отвечай на текущий вопрос. Начать заново: /cancel")
        return
    apply_start(message.chat.id)


@bot.message_handler(commands=["cancel"])
@_log_errors
def cmd_cancel(message):
    _log_async("cmd_cancel", chat=message.chat.id)
    if message.chat.id in APPLY_STATE:
        APPLY_STATE.pop(message.chat.id)
        delete_state_async(message.chat.id)
        bot.send_message(message.chat.id, "Заявка отменена. Начать заново: /apply",
                         reply_markup=main_menu_keyboard())
    else:
        bot.send_message(message.chat.id, "Нечего отменять — заявка сейчас не заполняется.")


@bot.message_handler(commands=["id"])
@_log_errors
def cmd_id(message):
    if message.chat.type in ("group", "supergroup", "channel"):
        bot.reply_to(message, f"ID этого чата: <code>{message.chat.id}</code>", parse_mode="HTML")
    else:
        bot.reply_to(message,
                     "Эта команда нужна в канале: добавь меня администратором в канал, "
                     "пришли /id там — и пришли мне этот ID для настройки ссылок на скриншоты.")


@bot.message_handler(content_types=["document"])
@_log_errors
def on_document(message):
    st = APPLY_STATE.get(message.chat.id)
    if st and st.get("waiting") != "form":
        f = st["fields"][st["ask"][st["step"]]]
        if f["type"] == "photo":
            bot.send_message(message.chat.id,
                             "Пришли скриншот как ФОТО 📎 — выбери картинку и отправь сообщением, "
                             "а не файлом (иначе ссылка для заявки не получится).")
            return
    bot.send_message(message.chat.id, "Файлы пока не поддерживаю 📄 Напиши вопрос текстом или /start.")


def _safe_typing(chat_id):
    try:
        bot.send_chat_action(chat_id, "typing")
    except Exception:
        pass

UPLOAD_CAP = 120  # максимум секунд на всю цепочку загрузки одного скрина

def _upload_capped(fid):
    """Загрузка с жёстким пределом времени: даже если какой-то сетевой вызов зависнет,
    обработчик не встанет — по истечении лимита вернём отказ и продолжим работу."""
    res = {}
    def _run():
        try:
            res["r"] = upload_photo_url(fid)
        except Exception as e:
            res["r"] = (None, f"внутренняя ошибка: {type(e).__name__}")
    th = threading.Thread(target=_run, daemon=True)
    th.start()
    th.join(UPLOAD_CAP)
    if th.is_alive():
        print("upload watchdog: превышено", UPLOAD_CAP, "сек", flush=True)
        return None, f"загрузка заняла больше {UPLOAD_CAP}с"
    r = res.get("r")
    return r if isinstance(r, tuple) else (None, "неизвестная ошибка")

def _accept_photo(chat_id, f, fid, extra=False):
    """Приём скриншота: мгновенное подтверждение, ссылка придёт фоном.
    extra=True — добавка к уже отвеченному пункту."""
    st = APPLY_STATE[chat_id]
    label = f["label"]
    word = f.get("photo_word") or _photo_word(label)
    with PHOTO_LOCK:
        st.setdefault("photo_links", {}).setdefault(label, [])
        st.setdefault("photo_fids", []).append((fid, label))
        st["vals"][label] = fid  # фото уже в заявке; ссылка догонит фоном
    _log_async("photo_recv", word=word, extra=extra, fid=str(fid)[:12])
    bot.send_message(
        chat_id,
        ("📸 Дополнительный скрин к «" + word + "» принят." if extra
         else "📸 Скриншот принят!") +
        "\nЗагружаю прямую ссылку — пришлю следующим сообщением (обычно меньше минуты).")
    def _bg():
        try:
            link, err = _upload_capped(fid)
            _log_async("upload_done", ok=bool(link), err=str(err)[:200])
            with PHOTO_LOCK:
                st_now = APPLY_STATE.get(chat_id)
                if st_now is not st:
                    return  # заявку отменили или начали заново — сохранять некуда
                if link:
                    st["photo_links"][label].append(link)
                    st["vals"][label] = link
                else:
                    st["photo_links"][label].append(None)
            n = len([l for l in st["photo_links"][label] if l])
            suffix = f" {n}" if n > 1 else ""
            if link:
                bot.send_message(
                    chat_id,
                    f"✅ Ссылка на скрин готова:\n{link}\n\n"
                    f"Код:\n<a href=\"{link}\">{word}{suffix}</a>")
            else:
                bot.send_message(
                    chat_id,
                    "⚠️ Прямую ссылку сделать не удалось: " + str(err) + ". "
                    "Если нужен именно линк — загрузи скрин вручную, например на postimages.org, "
                    "и пришли мне ссылку. Фото всё равно уже стоит в заявке.")
            save_state_async(chat_id)
        except Exception:
            import traceback
            _log_async("photo_bg_error", err=traceback.format_exc()[-800:])
    threading.Thread(target=_bg, daemon=True).start()


@bot.message_handler(content_types=["photo"])
@_log_errors
def on_photo(message):
    st = APPLY_STATE.get(message.chat.id)
    if not st:
        bot.send_message(message.chat.id,
                         "Скриншот приму при заполнении заявки 📝 Начать: /apply — "
                         "и пришли сначала форму заявки текстом, я подстроюсь под неё.")
        return
    if st.get("waiting") == "form":
        bot.send_message(message.chat.id,
                         "Сначала пришли форму заявки текстом (скопируй пункты с форума) 📝")
        return
    fid = message.photo[-1].file_id
    with PHOTO_LOCK:
        # 1) продолжение альбома: второй и далее скрин из той же группы — добавка к тому же пункту
        if message.media_group_id and message.media_group_id == st.get("last_mg") and st.get("last_mg_field"):
            f = st["fields"].get(st["last_mg_field"]) if isinstance(st.get("fields"), dict) else None
            if f is None:
                f = next((x for x in st["fields"] if x["label"] == st["last_mg_field"]), None)
            if f is not None and f["type"] == "photo":
                _accept_photo(message.chat.id, f, fid, extra=True)
                save_state_async(message.chat.id)
                return
        # 2) ответ на текущий фото-вопрос
        f = st["fields"][st["ask"][st["step"]]]
        if f["type"] == "photo":
            st["last_mg"] = message.media_group_id
            st["last_mg_field"] = f["label"]
            _accept_photo(message.chat.id, f, fid, extra=False)
            apply_advance(message.chat.id)
            return
        # 3) отдельный доп. скрин к предыдущему фото-пункту
        prev_f = st["fields"][st["ask"][st["step"] - 1]] if st["step"] > 0 else None
        if prev_f is not None and prev_f["type"] == "photo":
            _accept_photo(message.chat.id, prev_f, fid, extra=True)
            return
        bot.send_message(message.chat.id, "На этот вопрос жду текст ✍️. Скриншоты пригодятся дальше.")


@bot.message_handler(content_types=["text"])
@_log_errors
def on_text(message):
    q = (message.text or "").strip()
    if not q:
        return
    q = q[:4000]   # форма заявки может быть длинной; для поиска обрежем ниже
    q_low = q.lower().strip(" !.,-")
    # активная заявка: любой текст — ответ на текущий вопрос (кроме отмены)
    st = APPLY_STATE.get(message.chat.id)
    _log_async("text_recv", waiting=st.get("waiting") if st else None,
               step=st.get("step") if st else None, head=q[:80])
    if st:
        if q.strip().lower() == "/cancel" or q_low == "отмена":
            APPLY_STATE.pop(message.chat.id)
            delete_state_async(message.chat.id)
            bot.send_message(message.chat.id, "Заявка отменена. Начать заново: /apply",
                             reply_markup=main_menu_keyboard())
            return
        if st.get("waiting") == "org":
            if q.startswith("/"):
                bot.send_message(message.chat.id,
                                 "Жду название организации — напиши текстом. Отмена: /cancel")
                return
            st["org"] = q.strip()[:60]
            st["waiting"] = None
            if not st["ask"]:
                apply_finish(message.chat.id)
            else:
                apply_ask(message.chat.id)
                save_state_async(message.chat.id)
            return
        if st.get("waiting") == "form":
            if q.startswith("/"):
                bot.send_message(message.chat.id,
                                 "Жду форму заявки текстом, а не команду 🙂 Скопируй список пунктов с форума. "
                                 "Отмена: /cancel")
                return
            form = parse_form(q)
            if not form or len(form[1]) < 2:
                bot.send_message(message.chat.id,
                                 "Не похоже на форму заявки 🤔 Скопируй список пунктов целиком — каждая строка "
                                 "с двоеточием, например:\n\n"
                                 "1. Ваш игровой никнейм:\n2. Ваш игровой уровень:\n3. Скриншот статистики:\n\n"
                                 "Или напиши /cancel.")
                return
            apply_start(message.chat.id, form=form)
            return
        # доп. ссылка к предыдущему фото-пункту (скрин загружен вручную)
        if q.startswith("http") and st["step"] > 0:
            pf = st["fields"][st["ask"][st["step"] - 1]]
            if pf["type"] == "photo":
                st.setdefault("photo_links", {}).setdefault(pf["label"], []).append(q.strip())
                word = pf.get("photo_word") or _photo_word(pf["label"])
                n = len(st["photo_links"][pf["label"]])
                bot.send_message(message.chat.id,
                                 f"✅ Добавил ссылку к «{word}».\nКод:\n"
                                 f'<a href="{q.strip()}">{word + (" " + str(n) if n > 1 else "")}</a>')
                return
        f = st["fields"][st["ask"][st["step"]]]
        if f["type"] == "photo":
            if q_low in {"пропустить", "пропуск", "пропусти", "нет", "не надо", "не нужно", "скип"}:
                st["vals"][f["label"]] = "(пропущено)"
                apply_advance(message.chat.id)
                return
            if q.startswith("http"):
                st.setdefault("photo_links", {}).setdefault(f["label"], []).append(q.strip())
                st["vals"][f["label"]] = q.strip()
                bot.send_message(message.chat.id, "✅ Ссылку принял — она встанет в заявку.")
                apply_advance(message.chat.id)
                return
            bot.send_message(message.chat.id, "На этот вопрос нужен скриншот 📎 — пришли фото, "
                                              "напиши ссылку на уже загруженный скрин или «пропустить».")
            return
        if q.strip():
            st["vals"][f["label"]] = q.strip()
            apply_advance(message.chat.id)
        return
    # прислал форму заявки целиком? подстроимся под неё
    if len(q) > 150 and ":" in q:
        form = parse_form(q)
        if form and len(form[1]) >= 4:
            APPLY_STATE[message.chat.id] = {"pending": form}
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("✅ Заполнить по этой форме", callback_data="apply_form"))
            kb.add(types.InlineKeyboardButton("✖️ Нет, это вопрос по правилам", callback_data="no_form"))
            bot.send_message(message.chat.id,
                             "Похоже, ты прислал форму заявки 📝 Могу пройтись по каждому пункту по одному, "
                             "а в конце собрать готовый текст для отправки.",
                             reply_markup=kb)
            return
    q = q[:500]   # для поиска — ограничение длины
    # короткая болтовня — без поиска по базе
    if q_low in {"привет", "здравствуй", "здравствуйте", "ку", "хай", "hi", "hello", "салют", "йо", "прив"}:
        bot.send_message(message.chat.id,
                         "Привет! Я отвечаю на вопросы по правилам Matreshka RP 👋 Напиши вопрос текстом или выбери раздел в меню.",
                         reply_markup=main_menu_keyboard())
        return
    if q_low in {"спасибо", "спс", "спасиб", "пасиб", "пасибо", "благодарю", "спасибо большое", "спасибо огромное"}:
        bot.send_message(message.chat.id, "Пожалуйста! Если появятся вопросы — обращайся 🙂", reply_markup=menu_btn())
        return
    if q.startswith("/"):
        if q_low.rstrip(" ") in {"/rep", "/report"}:
            bot.send_message(message.chat.id,
                             "«/rep» — это команда внутри игры: напиши её в игровом чате, чтобы позвать администрацию.\n\n"
                             "А мне можно просто писать вопросы по правилам — например «как подать жалобу на админа».\n\n"
                             "Длинные разбирательства — <a href=\"https://forum.matrp.ru/\">НА ФОРУМЕ</a>.",
                             reply_markup=main_menu_keyboard(), parse_mode="HTML")
        else:
            bot.send_message(message.chat.id,
                             "Такой команды у меня нет — /start откроет меню.\n\n"
                             "А вопросы по правилам пиши просто текстом, без слэша.",
                             reply_markup=main_menu_keyboard())
        return
    if ("заяв" in q_low) and (len(q_low) <= 30):
        tokens = set(q_low.split())
        trigger = q_low.startswith(("подать заявк", "подать заявл", "хочу заявк", "заявк", "заявиться", "заявля")) \
            or bool(tokens & {"заявка", "заявку", "заявки", "заявление", "заявиться", "заявиться?"}) \
            or bool(tokens & {"пост", "зам", "замы", "зама", "заместитель", "заместителя",
                              "лидер", "лидера", "лидеры", "лидерам"}) \
            or ("заявк" in q_low and ("зам" in q_low or "лидер" in q_low))
        if trigger:
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("📝 Подать заявку", callback_data="apply"))
            bot.send_message(message.chat.id,
                             "📝 Пришли мне форму заявки текстом — скопируй список пунктов из темы на форуме, "
                             "и я подстроюсь под неё: пройдусь по каждому пункту и соберу готовую заявку.",
                             reply_markup=kb)
            return
    try:
        print("Вопрос:", q[:100], flush=True)
        answer, extra_btn = answer_for(q)

        if GEMINI_API_KEY and not answer:
            try:
                context = KB.top_context(q)
                answer = ask_gemini(q, context)
                for i in range(0, len(answer), MAX_MESSAGE_LEN):
                    bot.send_message(message.chat.id, answer[i:i + MAX_MESSAGE_LEN],
                                     reply_markup=menu_btn() if i + MAX_MESSAGE_LEN >= len(answer) else None,
                                     disable_web_page_preview=True)
                return
            except Exception as e:
                print("Gemini error:", repr(e), flush=True)

        if answer:
            text = "Вот что нашла по правилам:\n\n" + answer
            for i in range(0, len(text), MAX_MESSAGE_LEN):
                bot.send_message(message.chat.id, text[i:i + MAX_MESSAGE_LEN],
                                 reply_markup=extra_btn if i + MAX_MESSAGE_LEN >= len(text) else menu_btn(),
                                 disable_web_page_preview=True)
        else:
            bot.send_message(
                message.chat.id,
                "Не нашла подходящих пунктов 🤔\n\nПопробуй переформулировать или выбери раздел в меню. "
                "Сложные случаи (споры с администрацией, апелляции) решаются через репорт /rep в игре "
                "или <a href=\"https://forum.matrp.ru/\">НА ФОРУМЕ</a>.",
                reply_markup=main_menu_keyboard(), parse_mode="HTML",
            )
    except Exception as e:
        print("Ошибка ответа:", repr(e), flush=True)
        try:
            bot.send_message(message.chat.id,
                             "Что-то пошло не так при обработке вопроса 🤔 Попробуй задать его другими словами.",
                             reply_markup=main_menu_keyboard())
        except Exception:
            pass


def main():
    if not TOKEN:
        print("ОШИБКА: токен не найден.")
        print("Создай файл bot_token.txt рядом с bot.py и вставь в него токен из @BotFather.")
        raise SystemExit(1)
    print(f"Матрешка Ассистент запущена. Статей в базе: {len(KB.docs)}", flush=True)
    _log_async("bot_start", articles=len(KB.docs))
    load_states()
    if monitor:
        monitor.load_all()
        monitor.start_monitor_thread(bot)
    try:
        bot.set_my_commands([
            types.BotCommand("start", "Меню и разделы правил"),
            types.BotCommand("topics", "Все разделы базы знаний"),
            types.BotCommand("apply", "Заполнить заявку на пост"),
            types.BotCommand("cancel", "Отменить заполнение заявки"),
            types.BotCommand("ping", "Проверить, жив ли бот"),
        ])
        bot.set_chat_menu_button(menu_button=types.MenuButtonCommands())
        print("Меню команд установлено", flush=True)
    except Exception as e:
        print("Не удалось установить команды:", repr(e), flush=True)
    while True:
        try:
            bot.infinity_polling(timeout=25)
        except Exception as e:
            print("Перезапуск polling после ошибки:", repr(e), flush=True)
            _log_async("poll_error", err=repr(e)[:200])
            time.sleep(5)


@bot.message_handler(content_types=[
    "video", "video_note", "voice", "audio", "sticker", "animation", "location", "contact", "poll"])
@_log_errors
def on_other(message):
    _log_async("unknown_type", ct=getattr(message, "content_type", "?"))
    bot.send_message(message.chat.id,
                     "Этот тип сообщений пока не поддерживаю 🙈 Скриншоты пришли как ФОТО "
                     "(не файлом), а вопросы — просто текстом.")


if __name__ == "__main__":
    main()
