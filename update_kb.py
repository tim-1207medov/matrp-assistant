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


def collect_forum():
    FORUMS = {"admin_rules": "pravila-dla-administracii.1955", "complaints": "pravila-podaci-zalob.2491"}
    titles = {"admin_rules": "Правила для Администрации", "complaints": "Правила подачи жалоб"}
    docs = []
    for cat, slug in FORUMS.items():
        page = 1
        links = {}
        while True:
            u = f"https://forum.matrp.ru/index.php?forums/{slug}/" + (f"page-{page}" if page > 1 else "")
            try:
                html = get(u)
            except Exception:
                break
            for _slug, tid in re.findall(r'href="(/index\.php\?threads/([a-z0-9\-]+)\.(\d+)/)"', html):
                pass
            found = re.findall(r'href="(/index\.php\?threads/([a-z0-9\-]+)\.(\d+)/)"', html)
            new = False
            for _prefix, _slug, tid in found:
                if tid not in links:
                    links[tid] = _slug
                    new = True
            if not new:
                break
            page += 1
            time.sleep(0.3)
        for tid, _slug in links.items():
            path = f"/index.php?threads/{_slug}.{tid}/"
            try:
                html = get("https://forum.matrp.ru" + path)
                soup = bs4.BeautifulSoup(html, "html.parser")
                title = soup.title.get_text(strip=True).replace("| Форум Матрешки", "").strip()
                arts = soup.select("article .message-body")
                text = arts[0].get_text("\n", strip=True) if arts else ""
                if len(text.strip()) > 50:
                    docs.append({"category": cat, "category_title": titles[cat],
                                 "title": title, "url": "https://forum.matrp.ru" + path, "text": text})
                time.sleep(0.4)
            except Exception as e:
                print("skip", tid, repr(e))
        print(cat, len(links))
    return docs


if __name__ == "__main__":
    print("Скачиваю базу знаний...")
    docs = collect_kb()
    print("Скачиваю правила форума...")
    docs += collect_forum()
    out = "kb_data.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, indent=1)
    print("Готово:", len(docs), "статей ->", out)
