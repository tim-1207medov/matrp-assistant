#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
monitor.py — слёты недвижимости Matreshka RP (модуль Матрешка Ассистент).

Только стандартная библиотека. Новых зависимостей нет.

  • Раздел «🏠 Слёты недвижимости» в меню бота (колбэки с префиксом slet_)
  • Подписки: серверы (1–34), типы имущества, минимальная гос-цена
  • Фоновый поток опрашивает публичную карту matrp.ru раз в MT_INTERVAL сек
  • Алерты: СЛЕТ (владелец пропал), смена владельца, изменение цены свободного
  • Состояние живёт между перезапусками Actions: подписки и снимок — в state/
    через GitHub Contents API (тот же механизм, что у черновиков заявок)
"""

import json
import os
import threading
import time
import urllib.parse
import urllib.request

from telebot import types

_InlineKB = types.InlineKeyboardMarkup
_InlineBtn = types.InlineKeyboardButton

SITE_DATA_URL = "https://matrp.ru/handlers/siteData"
MAX_SERVERS = 34

CATS = [
    ("house", "Дома", "houses"),
    ("biz", "Бизнесы", "business"),
    ("fuel", "АЗС", "fuel_stations"),
    ("garage", "Гаражи", "garages"),
]
CAT_LABEL = {k: lbl for k, lbl, _ in CATS}
CAT_EMOJI = {"house": "🏠", "biz": "🏬", "fuel": "⛽", "garage": "📦"}
CAT_TITLE = {"house": "Дом", "biz": "Бизнес", "fuel": "АЗС", "garage": "Гараж"}

PRICE_FILTERS = [("any", "Любая", 0), ("1m", "1 млн+", 1000000),
                 ("3m", "3 млн+", 3000000), ("10m", "10 млн+", 10000000)]
PRICE_LABEL = {k: lbl for k, lbl, _ in PRICE_FILTERS}
PRICE_MIN = {k: v for k, _, v in PRICE_FILTERS}

USERS_FILE = "state/slet_users.json"
SNAPSHOT_FILE = "state/slet_snapshot.json"

_bot = None
_started = False

_users = {}
_users_lock = threading.Lock()
_snapshot = {}
_snap_lock = threading.Lock()
_snapshot_dirty = False


# ---------------- GitHub state ----------------

def _gh_cfg():
    return (os.environ.get("GH_TOKEN", "").strip(),
            os.environ.get("GITHUB_REPOSITORY", "").strip())


def _gh_load(name, default=None):
    tok, repo = _gh_cfg()
    if not (tok and repo):
        return default
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
    url = "https://raw.githubusercontent.com/%s/%s/%s" % (repo, branch, name)
    try:
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + tok, "User-Agent": "matrp-assistant"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read(16 << 20).decode("utf-8"))
    except Exception:
        return default


def _gh_save(name, data):
    tok, repo = _gh_cfg()
    if not (tok and repo):
        return False
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
    api = "https://api.github.com/repos/%s/contents/%s" % (repo, name)
    try:
        import base64
        meta = None
        try:
            req = urllib.request.Request(api + "?ref=" + branch, headers={
                "Authorization": "Bearer " + tok, "User-Agent": "matrp-assistant"})
            with urllib.request.urlopen(req, timeout=20) as r:
                meta = json.loads(r.read(65536).decode())
        except Exception as e:
            if getattr(e, "code", None) != 404:
                raise
        body = {"message": "monitor: state update",
                "content": base64.b64encode(
                    json.dumps(data, ensure_ascii=False).encode()).decode(),
                "branch": branch}
        if meta and meta.get("sha"):
            body["sha"] = meta["sha"]
        req = urllib.request.Request(api, data=json.dumps(body).encode(), headers={
            "Authorization": "Bearer " + tok,
            "Accept": "application/vnd.github+json",
            "User-Agent": "matrp-assistant",
            "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read(65536)
        return True
    except Exception as e:
        print("monitor: state save failed:", repr(e)[:160], flush=True)
        return False


# ---------------- Сеть ----------------

def fetch_server(server, timeout=25):
    """{cat: {id: [owner_id, owner_name, price]}} для одного сервера."""
    body = urllib.parse.urlencode({"type": "maps", "server": server}).encode()
    req = urllib.request.Request(
        SITE_DATA_URL + "?region=RU", data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded",
                 "User-Agent": "Mozilla/5.0 (compatible; matrp-slet-monitor)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read(8 << 20).decode("utf-8"))
    data = None
    if isinstance(d, dict):
        if d.get("server") == server and isinstance(d.get("data"), dict):
            data = d["data"]
        else:
            data = d.get(str(server)) or d.get(server)
    if not isinstance(data, dict):
        raise ValueError("unexpected response shape")
    out = {}
    for key, _lbl, api_key in CATS:
        objs = {}
        for it in (data.get(api_key) or []):
            try:
                iid = int(it.get("id", 0))
            except (TypeError, ValueError):
                continue
            oid = it.get("owner_id") or it.get("owner") or 0
            try:
                oid = int(oid or 0)
            except (TypeError, ValueError):
                oid = 0
            try:
                price = int(it.get("price") or 0)
            except (TypeError, ValueError):
                price = 0
            objs[iid] = [oid, str(it.get("owner_name") or ""), price]
        out[key] = objs
    return out


def _owner_str(obj):
    oid, oname, _ = obj
    if not oid:
        return None
    return "%s (id %d)" % (oname or "—", oid)


def _fmt_rub(v):
    return "{:,}".format(v).replace(",", " ") + " руб."


# ---------------- Подписки ----------------

def _save_users():
    with _users_lock:
        data = dict(_users)
    _gh_save(USERS_FILE, data)


def load_all():
    data = _gh_load(USERS_FILE)
    with _users_lock:
        if isinstance(data, dict):
            _users.clear()
            _users.update({str(k): v for k, v in data.items()})
    print("monitor: подписок загружено:", len(_users), flush=True)
    loaded = _gh_load(SNAPSHOT_FILE)
    with _snap_lock:
        if isinstance(loaded, dict):
            _snapshot.update(loaded)
            print("monitor: снимок имущества восстановлен из state/", flush=True)


def get_user(chat_id):
    with _users_lock:
        return dict(_users.get(str(chat_id), {}))


def set_user(chat_id, cfg):
    with _users_lock:
        _users[str(chat_id)] = cfg
    _save_users()


def _subscribed(server, cat, obj_price):
    hits = []
    with _users_lock:
        items = list(_users.items())
    for chat_id, cfg in items:
        if server not in cfg.get("servers", []):
            continue
        if cat not in cfg.get("cats", []):
            continue
        if obj_price < PRICE_MIN.get(cfg.get("min_price", "any"), 0):
            continue
        hits.append(chat_id)
    return hits


# ---------------- Уведомления ----------------

def _alert_text(server, cat, iid, kind, old, new):
    title = {"slet": "⚡ СЛЕТ", "owner": "🔄 НОВЫЙ ВЛАДЕЛЕЦ",
             "price": "📉 ИЗМЕНЕНИЕ ЦЕНЫ"}[kind]
    lines = ["%s — сервер #%d" % (title, server),
             "%s %s #%d" % (CAT_EMOJI[cat], CAT_TITLE[cat], iid)]
    if kind == "slet":
        if _owner_str(old):
            lines.append("Прежний владелец: " + _owner_str(old))
        lines.append("Гос-цена: " + _fmt_rub(new[2]))
    elif kind == "owner":
        lines.append("Купил: " + (_owner_str(new) or "—"))
        if _owner_str(old):
            lines.append("Прежний: " + _owner_str(old))
        lines.append("Гос-цена: " + _fmt_rub(new[2]))
    else:
        sign = "↓" if new[2] < old[2] else "↑"
        lines.append("Было: %s %s Стало: %s" % (_fmt_rub(old[2]), sign, _fmt_rub(new[2])))
    lines.append("Карта: matrp.ru/map, сервер #%d, объект #%d" % (server, iid))
    return "\n".join(lines)


def _notify(server, cat, iid, kind, old, new):
    text = _alert_text(server, cat, iid, kind, old, new)
    for chat_id in _subscribed(server, cat, new[2]):
        try:
            _bot.send_message(int(chat_id), text)
        except Exception as e:
            print("monitor: send failed:", repr(e)[:120], flush=True)


# ---------------- Сравнение ----------------

def diff(old_data, new_data):
    events = []
    for key, _lbl, _api in CATS:
        old_map = old_data.get(key, {})
        new_map = new_data.get(key, {})
        for iid, new in new_map.items():
            old = old_map.get(iid)
            if old is None:
                continue
            if old[0] and not new[0]:
                events.append((key, iid, "slet", old, new))
            elif old[0] != new[0]:
                events.append((key, iid, "owner", old, new))
            elif not old[0] and not new[0] and old[2] != new[2]:
                events.append((key, iid, "price", old, new))
    return events


def poll_all_servers():
    """Один проход по всем серверам. Возвращает число событий."""
    global _snapshot_dirty
    total = 0
    for server in range(1, MAX_SERVERS + 1):
        try:
            new_data = fetch_server(server)
        except Exception as e:
            print("monitor: server #%d fetch failed: %s" % (server, repr(e)[:120]),
                  flush=True)
            continue
        with _snap_lock:
            old_data = _snapshot.get(server)
        if isinstance(old_data, dict):
            for cat, iid, kind, old, new in diff(old_data, new_data):
                _notify(server, cat, iid, kind, old, new)
                total += 1
        with _snap_lock:
            _snapshot[server] = new_data
            _snapshot_dirty = True
        time.sleep(0.3)
    return total


def _monitor_loop():
    interval = max(120, int(os.environ.get("MT_INTERVAL", "600") or "600"))
    print("monitor: поток опроса запущен, интервал %ds" % interval, flush=True)
    while True:
        try:
            n = poll_all_servers()
            with _snap_lock:
                dirty = _snapshot_dirty
                _snapshot_dirty = False
                snap = dict(_snapshot)
            if dirty:
                _gh_save(SNAPSHOT_FILE, snap)
            print("monitor: цикл готов, событий: %d" % n, flush=True)
        except Exception as e:
            print("monitor: ошибка цикла:", repr(e)[:200], flush=True)
        time.sleep(interval)


def start_monitor_thread(bot):
    global _bot, _started
    _bot = bot
    if _started:
        return
    _started = True
    threading.Thread(target=_monitor_loop, daemon=True).start()
    print("monitor: фон-поток слётов запущен", flush=True)


# ---------------- UI ----------------

def _edit_or_send(bot, call, text, kb):
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              reply_markup=kb)
    except Exception:
        bot.send_message(call.message.chat.id, text, reply_markup=kb)


def menu_kb(cfg):
    kb = _InlineKB(row_width=1)
    kb.add(_InlineBtn("🗺 Серверы (%d)" % len(cfg.get("servers", [])), "slet_srv"))
    kb.add(_InlineBtn("📦 Имущество (%d)" % len(cfg.get("cats", [])), "slet_cat"))
    kb.add(_InlineBtn("💰 Мин. цена: %s" % PRICE_LABEL.get(cfg.get("min_price", "any")),
                      "slet_price"))
    kb.add(_InlineBtn("🔍 Что сейчас свободно", "slet_free"))
    kb.add(_InlineBtn("🔔 Подписаться на слёты", "slet_on"))
    kb.add(_InlineBtn("🔕 Отписаться", "slet_off"))
    kb.add(_InlineBtn("↩️ В меню", "menu"))
    return kb


def _menu_text(cfg):
    servers = ", ".join("#%d" % s for s in sorted(cfg.get("servers", []))) or "не выбраны"
    cats = ", ".join(CAT_LABEL[c] for c in cfg.get("cats", [])) or "не выбрано"
    return ("🏠 Слёты недвижимости\n\n"
            "Серверы: %s\n"
            "Имущество: %s\n"
            "Мин. гос-цена: %s\n\n"
            "Выбери серверы и имущество — получишь уведомление, когда "
            "что-то слетает или переходит новому владельцу."
            % (servers, cats, PRICE_LABEL.get(cfg.get("min_price", "any"))))


def srv_kb(cfg):
    kb = _InlineKB(row_width=6)
    sel = set(cfg.get("servers", []))
    kb.add(*[_InlineBtn(("✅ " if s in sel else "") + str(s), "slet_tog_srv:%d" % s)
             for s in range(1, MAX_SERVERS + 1)])
    kb.add(_InlineBtn("✔ Выбрать все", "slet_srv_all"))
    kb.add(_InlineBtn("✖ Снять все", "slet_srv_none"))
    kb.add(_InlineBtn("◀️ Назад", "slet_menu"))
    return kb


def cat_kb(cfg):
    kb = _InlineKB(row_width=2)
    sel = set(cfg.get("cats", []))
    kb.add(*[_InlineBtn(("✅ " if key in sel else "") + lbl, "slet_tog_cat:%s" % key)
             for key, lbl, _ in CATS])
    kb.add(_InlineBtn("◀️ Назад", "slet_menu"))
    return kb


def price_kb(cfg):
    kb = _InlineKB(row_width=2)
    cur = cfg.get("min_price", "any")
    kb.add(*[_InlineBtn(("✅ " if key == cur else "") + lbl, "slet_set_price:%s" % key)
             for key, lbl, _ in PRICE_FILTERS])
    kb.add(_InlineBtn("◀️ Назад", "slet_menu"))
    return kb


def _servers_menu_kb():
    kb = _InlineKB(row_width=6)
    kb.add(*[_InlineBtn(str(s), "slet_show_srv:%d" % s)
             for s in range(1, MAX_SERVERS + 1)])
    kb.add(_InlineBtn("◀️ Назад", "slet_menu"))
    return kb


def _free_text(server, data=None):
    try:
        if data is None:
            data = fetch_server(server)
    except Exception as e:
        return "Не удалось получить данные сервера #%d: %s" % (server, repr(e)[:120])
    out = ["🔍 Сервер #%d — свободно:" % server]
    total = 0
    for key, lbl, _ in CATS:
        objs = sorted([(iid, o[2]) for iid, o in (data.get(key) or {}).items() if not o[0]],
                      key=lambda x: (x[1], x[0]))
        if not objs:
            continue
        total += len(objs)
        out.append("")
        out.append("%s %s (%d):" % (CAT_EMOJI[key], lbl, len(objs)))
        out.append(", ".join("#%d %s" % (iid, _fmt_rub(p)) for iid, p in objs[:30]))
    if total == 0:
        out.append("Свободного имущества нет — всё занято.")
    text = "\n".join(out)
    if len(text) > 3800:
        text = text[:3790] + "…"
    return text


def on_callback(bot, call):
    global _bot
    _bot = bot
    data = call.data or ""
    chat_id = call.message.chat.id
    try:
        if data == "slet_menu":
            cfg = get_user(chat_id)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, _menu_text(cfg), menu_kb(cfg))
        elif data == "slet_srv":
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "🗺 Выбери серверы (тап переключает):", srv_kb(get_user(chat_id)))
        elif data.startswith("slet_tog_srv:"):
            s = int(data.split(":", 1)[1])
            cfg = get_user(chat_id)
            sel = set(cfg.get("servers", []))
            sel.symmetric_difference_update({s})
            cfg["servers"] = sorted(sel)
            set_user(chat_id, cfg)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "🗺 Выбери серверы (тап переключает):", srv_kb(cfg))
        elif data == "slet_srv_all":
            cfg = get_user(chat_id)
            cfg["servers"] = list(range(1, MAX_SERVERS + 1))
            set_user(chat_id, cfg)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "🗺 Выбери серверы (тап переключает):", srv_kb(cfg))
        elif data == "slet_srv_none":
            cfg = get_user(chat_id)
            cfg["servers"] = []
            set_user(chat_id, cfg)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "🗺 Выбери серверы (тап переключает):", srv_kb(cfg))
        elif data == "slet_cat":
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "📦 Выбери типы имущества (тап переключает):", cat_kb(get_user(chat_id)))
        elif data.startswith("slet_tog_cat:"):
            key = data.split(":", 1)[1]
            cfg = get_user(chat_id)
            sel = set(cfg.get("cats", []))
            sel.symmetric_difference_update({key})
            cfg["cats"] = sorted(sel)
            set_user(chat_id, cfg)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "📦 Выбери типы имущества (тап переключает):", cat_kb(cfg))
        elif data == "slet_price":
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "💰 Минимальная гос-цена объекта:", price_kb(get_user(chat_id)))
        elif data.startswith("slet_set_price:"):
            cfg = get_user(chat_id)
            cfg["min_price"] = data.split(":", 1)[1]
            set_user(chat_id, cfg)
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "💰 Минимальная гос-цена объекта:", price_kb(cfg))
        elif data == "slet_free":
            bot.answer_callback_query(call.id)
            _edit_or_send(bot, call, "🔍 Выбери сервер:", _servers_menu_kb())
        elif data.startswith("slet_show_srv:"):
            s = int(data.split(":", 1)[1])
            bot.answer_callback_query(call.id)
            with _snap_lock:
                snap = _snapshot.get(s)
            bot.send_message(chat_id, _free_text(s, snap))
        elif data == "slet_on":
            cfg = get_user(chat_id)
            if not cfg.get("servers") or not cfg.get("cats"):
                bot.answer_callback_query(call.id, "Выбери серверы и имущество!", show_alert=True)
            else:
                bot.answer_callback_query(call.id)
                _edit_or_send(bot, call, "🔔 Подписка включена!\n\n" + _menu_text(cfg), menu_kb(cfg))
        elif data == "slet_off":
            cfg = get_user(chat_id)
            set_user(chat_id, {"servers": [], "cats": [],
                               "min_price": cfg.get("min_price", "any")})
            bot.answer_callback_query(call.id, "Подписка отключена")
            fresh = get_user(chat_id)
            _edit_or_send(bot, call, _menu_text(fresh), menu_kb(fresh))
    except Exception as e:
        print("monitor: callback error:", repr(e)[:200], flush=True)
        try:
            bot.answer_callback_query(call.id, "Ошибка, попробуй ещё раз")
        except Exception:
            pass
