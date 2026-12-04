# -*- coding: utf-8 -*-
"""Обновление базы правил Матрешки: перекачивает kb_data.json с support.matrp.ru и forum.matrp.ru."""
import json
import re
import ssl
import time
import urllib.request

import bs4

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

UA = "Mozilla/5.0"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        return r.read().decode("utf-8", "replace")


def collect_kb():
    from concurrent.futures import ThreadPoolExecutor, as_completed
    main_html = get("https://support.matrp.ru/hc/knowledge_base/ru")
    cat_links = set(re.findall(r'/hc/knowledge_base/ru/categories/([a-z0-9_\-]+)', main_html))
    pat = re.compile(r'href="(/hc/knowledge_base/articles/\d+-[^"]*)"')
    links = []
    for cat in sorted(cat_links):
        page = 1
        seen = set()
        while True:
            u = f"https://support.matrp.ru/hc/knowledge_base/ru/categories/{cat}" + (f"/page-{page}" if page > 1 else "")
            try:
                html = get(u)
            except Exception:
                break
            found = pat.findall(html)
            new = [f for f in found if f not in seen]
            if not new:
                break
            for f in new:
                seen.add(f)
                links.append((cat, f))
            page += 1
    print(f"  статей на выборку — {len(links)}", flush=True)

    def one(item):
        cat, link = item
        try:
            html = get("https://support.matrp.ru" + link)
            soup = bs4.BeautifulSoup(html, "html.parser")
            title = next((h1.get_text(strip=True) for h1 in soup.find_all(["h1", "h2"])
                          if h1.get_text(strip=True) and h1.get_text(strip=True) != "МАТРЕШКА RP"), link)
            art = soup.find("article") or soup.find("main") or soup.body
            text = art.get_text("\n", strip=True) if art else ""
            if len(text.strip()) <= 50:
                return None
            return {"category": cat, "category_title": cat, "title": title,
                    "url": "https://support.matrp.ru" + link, "text": text}
        except Exception as e:
            print("  skip", link, repr(e)[:70], flush=True)
            return None

    docs = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for r in as_completed([pool.submit(one, i) for i in links]):
            if r.result():
                docs.append(r.result())
    return docs


def collect_kb():
    main_html = get("https://support.matrp.ru/hc/knowledge_base/ru")
    cat_links = set(re.findall(r'/hc/knowledge_base/ru/categories/([a-z0-9\-]+)', main_html))
    pat = re.compile(r'href="(/hc/knowledge_base/articles/\d+-[^"]*)"')
    docs = []
    for cat in sorted(cat_links):
        page = 1
        links = {}
        while True:
            u = f"https://support.matrp.ru/hc/knowledge_base/ru/categories/{cat}" + (f"/page-{page}" if page > 1 else "")
            try:
                html = get(u)
            except Exception:
                break
            found = pat.findall(html)
            new = [f for f in found if f not in links]
            if not new:
                break
            for f in new:
                links[f] = True
            page += 1
            time.sleep(0.2)
        for link in links:
            try:
                html = get("https://support.matrp.ru" + link)
                soup = bs4.BeautifulSoup(html, "html.parser")
                title = next((h1.get_text(strip=True) for h1 in soup.find_all(["h1", "h2"])
                              if h1.get_text(strip=True) and h1.get_text(strip=True) != "МАТРЕШКА RP"), link)
                art = soup.find("article") or soup.find("main") or soup.body
                text = art.get_text("\n", strip=True) if art else ""
                docs.append({"category": cat, "category_title": cat, "title": title,
                             "url": "https://support.matrp.ru" + link, "text": text})
                time.sleep(0.2)
            except Exception as e:
                print("skip", link, repr(e))
        print(cat, len(links))
    return docs


# Разделы форума, которые собираем: (категория, название, [разделы], фильтр заголовков)
# Фильтр None = брать всё, кроме внутреннего мусора (EXCLUDE_RE).
FORUM_SECTIONS = [
    ("server1_orgs", "Организации Сервера #1",
     ["gosudarstvennye-organizacii.19", "nelegalnye-organizacii.20",
      "pravitelstvo-oblasti.40", "armia.42", "gorodskaa-bolnica.45", "gtrk-temp.47",
      "policia.49", "sgb.51", "mcs.69", "opg-offniki.52", "opg-tambovskoe.53", "opg-kavkazskoe.72"],
     None),
    ("unofficial_orgs", "Неофициальные организации",
     ["neoficialnye-organizacii.3472"], r"(правил|информаци|info|официально)"),
    ("leader_applications", "Заявления на пост лидера",
     ["zaavlenia-na-post-lidera.179"], r"(заявлени)"),
    ("events_forum", "Мероприятия", ["meropriatia.3470"], None),
    ("for_newbies", "Для новичков", ["dla-novickov.2243"], None),
    ("ready_info", "Готовая информация", ["gotovaa-informacia.124"], None),
    ("market_rules", "Игровой рынок", ["igrovoj-rynok.22"], r"(правил|памятк|инструкц|оформлени)"),
]

# Внутренний мусор в организационных разделах не собираем
EXCLUDE_RE = re.compile(
    r"(заявлен|отчет|отчёт|рапорт|жалоб|приказ|анкет|набор|вступлен|перевод|восстановлен|"
    r"кадровые|черный список|чёрный список|повышение в должности|залоб)", re.I)

INCLUDE_RE = re.compile(
    r"(руководств|инструкц|надзор|патрульн|служб|кубок|расписан|построени|подразделени|"
    r"реестр|штаб|ико|устав|система повышен|система снят|информаци|правил|коап|ук рф|"
    r"критерии|постановлен|гайд|faq|памятк|оформлени|федеральн|лектор|лент|новост)", re.I)

ORG_NAMES = ["Матрешка 01", "Правительство", "Городская Больница", "ГТРК Темп", "Полиция",
             "СГБ", "МЧС", "Оффники", "Тамбовское", "Кавказское", "Rоссии", "Армия"]

ORG_SLUG2NAME = {
    "pravitelstvo-oblasti": "Правительство", "armia": "Армия",
    "gorodskaa-bolnica": "Городская Больница", "gtrk-temp": "ГТРК Темп",
    "policia": "Полиция", "sgb": "СГБ", "mcs": "МЧС",
    "opg-offniki": "Оффники", "opg-tambovskoe": "Тамбовское", "opg-kavkazskoe": "Кавказское",
}


def clean_title(t):
    t = re.sub(r"^(ЗАКРЕПЛЕНО|ВАЖНО|ИНФОРМАЦИЯ|НЕ АКТУАЛЬНО|ОТКРЫТО|ЗАКРЫТО|ОЖИДАЕТ РЕШЕНИЯ|"
               r"ОБСУЖДЕНИЕ|\[ШАБЛОН\]|ОБЪЯВЛЕНИЕ|ГАЙД)+", "", t)
    org = None
    for o in ORG_NAMES:
        if o.lower() in t.lower():
            org = o
            break
    if " | " in t:
        t = t.split(" | ", 1)[1]
    t = re.sub(r"[\U0001F1F7-\U0001F1FF🪖🚔🩺🚑]+\s*$", "", t).strip()
    return re.sub(r"\s+", " ", t).strip()


def thread_pages(section, max_pages=40):
    """Все треды раздела с пагинацией: {tid: path}."""
    links = {}
    for page in range(1, max_pages + 1):
        u = f"https://forum.matrp.ru/index.php?forums/{section}/" + (f"page-{page}" if page > 1 else "")
        try:
            html = get(u)
        except Exception:
            break
        found = re.findall(r'href="(/index\.php\?threads/([a-z0-9\-]+)\.(\d+)/)"', html)
        new = False
        for path, _slug, tid in found:
            if tid not in links:
                links[tid] = path
                new = True
        if not new:
            break
        time.sleep(0.2)
    return links


def fetch_thread(path, keep_fn):
    try:
        html = get("https://forum.matrp.ru" + path)
        soup = bs4.BeautifulSoup(html, "html.parser")
        h = soup.select_one("h1.p-title-value")
        title = h.get_text(strip=True) if h else ""
        if not title:
            title = soup.title.get_text(strip=True).replace("| Форум Матрешки", "").strip()
        arts = soup.select("article .message-body")
        text = arts[0].get_text("\n", strip=True) if arts else ""
        if len(text.strip()) <= 50:
            return None
        if keep_fn and not keep_fn(title):
            return None
        return {"title": title, "text": text, "url": "https://forum.matrp.ru" + path}
    except Exception as e:
        print("  skip", path, repr(e)[:70])
        return None


def collect_forum_sections(progress_cb=None):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    docs = []
    for cat, cat_title, sections, title_re in FORUM_SECTIONS:
        if title_re:
            keep_fn = (lambda t, tr=title_re: bool(tr.search(t, re.I)))
        else:
            keep_fn = (lambda t: not EXCLUDE_RE.search(t))
        if cat == "server1_orgs":
            keep_fn = (lambda t: bool(INCLUDE_RE.search(t)) and not EXCLUDE_RE.search(t))
        # 1. листинги разделов последовательно
        jobs = []
        seen_tid = set()
        for section in sections:
            for tid, path in thread_pages(section).items():
                if tid not in seen_tid:
                    seen_tid.add(tid)
                    jobs.append((section, tid, path))
        print(f"  {cat}: тредов на выборку — {len(jobs)}", flush=True)
        # 2. треды параллельно
        got = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = {pool.submit(fetch_thread, path, keep_fn): (section, path) for _s, _t, path in jobs}
            for fut in as_completed(futs):
                d = fut.result()
                if d:
                    section, path = futs[fut]
                    t = clean_title(d["title"])
                    mm = re.search(r"threads/([a-z0-9\-]+)\.", path)
                    slug = mm.group(1) if mm else ""
                    if cat == "server1_orgs":
                        for s, name in ORG_SLUG2NAME.items():
                            if name and slug.startswith(s) and name.lower() not in t.lower():
                                t = f"{name} — {t}"
                                break
                    got.append({"category": cat, "category_title": cat_title,
                                "title": t, "url": d["url"], "text": d["text"]})
        print(f"  {cat}: собрано {len(got)}", flush=True)
        docs.extend(got)
        if progress_cb:
            progress_cb(cat, docs)
    return docs


def norm_title(t):
    return re.sub(r"[^a-zа-я0-9]", "", t.lower())[:60]


def git_checkpoint(kb, msg):
    with open("kb_data.json", "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=1)
    import subprocess
    token = os.environ.get("GH_TOKEN", "")
    url = f"https://x-access-token:{token}@github.com/tim-1207medov/matrp-assistant.git"
    subprocess.run(["git", "add", "kb_data.json"], check=False)
    subprocess.run(["git", "-c", "user.name=alice-bot", "-c", "user.email=alice@bot.local",
                    "commit", "-m", msg], check=False, capture_output=True)
    subprocess.run(["git", "push", url, "HEAD:main"], check=False, capture_output=True)
    print("  чекпоинт в GitHub:", len(kb), "статей", flush=True)


if __name__ == "__main__":
    import os
    out = "kb_data.json"
    existing = []
    if os.path.exists(out):
        with open(out, encoding="utf-8") as f:
            existing = json.load(f)
    have_urls = {d.get("url") for d in existing}
    have_titles = {norm_title(d["title"]) for d in existing}

    print("Скачиваю базу знаний support.matrp.ru...", flush=True)
    try:
        fresh = collect_kb()
        added = 0
        for d in fresh:
            if d["url"] not in have_urls and norm_title(d["title"]) not in have_titles:
                existing.append(d)
                have_urls.add(d["url"])
                have_titles.add(norm_title(d["title"]))
                added += 1
        print("  новых с support:", added, flush=True)
    except Exception as e:
        print("  support недоступен, оставляем как есть:", repr(e)[:120], flush=True)

    print("Скачиваю разделы форума...", flush=True)
    for d in collect_forum_sections(progress_cb=lambda cat, docs: None):
        if d["url"] not in have_urls and norm_title(d["title"]) not in have_titles:
            existing.append(d)
            have_urls.add(d["url"])
            have_titles.add(norm_title(d["title"]))

    git_checkpoint(existing, "kb_data.json: добавлены статьи со всех официальных разделов форума")
    print("Готово:", len(existing), "статей ->", out)