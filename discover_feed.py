"""Busca el feed RSS/Atom de una web. Uso: venv/bin/python discover_feed.py https://www.3djuegos.com [...]"""
import re, sys, socket, urllib.request, urllib.parse, feedparser
socket.setdefaulttimeout(20)
UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
COMUNES = ["feed", "feed/", "rss", "rss/", "rss.xml", "feed.xml", "index.xml", "feeds/noticias.rss", "rss/noticias", "feeds/news", "rss/portada", "noticias/rss"]
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}))
    return r.read().decode("utf-8", "replace")
def prueba(u):
    try:
        p = feedparser.parse(u)
        return len(p.entries), (p.entries[0].get("title", "") if p.entries else "")
    except Exception:
        return 0, ""
for site in sys.argv[1:]:
    site = site.rstrip("/")
    print("==", site)
    cand = []
    try:
        html = get(site)
        for tag in re.findall(r"<link[^>]+>", html, re.I):
            if re.search(r"(rss|atom)\+xml", tag, re.I) and (m := re.search(r'href=["\']([^"\']+)', tag, re.I)):
                cand.append(urllib.parse.urljoin(site + "/", m.group(1)))
        cand += [urllib.parse.urljoin(site + "/", m) for m in re.findall(r'href=["\']([^"\']*(?:rss|feed)[^"\']*)', html, re.I)[:15]]
    except Exception as e:
        print("  no se pudo leer la portada:", e)
    cand += [f"{site}/{c}" for c in COMUNES]
    vistos = set()
    for u in cand:
        if u in vistos: continue
        vistos.add(u)
        n, t = prueba(u)
        if n: print(f"  OK {n:3d} entradas  {u}\n      p.ej. {t[:70]}")
