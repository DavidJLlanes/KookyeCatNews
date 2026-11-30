import calendar, json, re, socket, sys, time
from urllib.parse import urlparse
import feedparser
from db import connect, load_config, now
from images import entry_image

socket.setdefaulttimeout(20)   # feedparser no tiene timeout propio: un feed colgado bloqueaba toda la ejecución
feedparser.USER_AGENT = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"

TAG = re.compile(r"<[^>]+>")

def clean(t):
    t = TAG.sub(" ", t or "")
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def ingest(cfg, feeds_path="feeds.json"):
    con = connect(cfg)
    with open(feeds_path, encoding="utf-8") as f:
        feeds = json.load(f)["feeds"]
    new = 0
    for fd in feeds:
        try:
            parsed = feedparser.parse(fd["url"])
        except Exception as e:
            print(f"[ingest] {fd['name']}: error {e}", file=sys.stderr)
            continue
        if parsed.bozo and not parsed.entries:
            print(f"[ingest] {fd['name']}: feed no legible", file=sys.stderr)
            continue
        for e in parsed.entries:
            url = e.get("link")
            if not url:
                continue
            ts = e.get("published_parsed") or e.get("updated_parsed")
            published = calendar.timegm(ts) if ts else now()
            # Solo título + resumen del feed. No se descarga el artículo completo.
            summary = clean(e.get("summary", ""))[:700]
            try:
                con.execute(
                    "INSERT INTO articles(url,source,domain,official,title,summary,published,fetched,image)"
                    " VALUES(?,?,?,?,?,?,?,?,?)",
                    (url, fd["name"], urlparse(url).netloc.replace("www.", ""),
                     1 if fd.get("official") else 0, clean(e.get("title", "")),
                     summary, published, now(), entry_image(e)))
                new += 1
            except Exception:
                img = entry_image(e)  # duplicado: solo completamos la imagen si faltaba
                if img:
                    con.execute("UPDATE articles SET image=? WHERE url=? AND image IS NULL", (img, url))
    con.commit()
    print(f"[ingest] {new} artículos nuevos")
    return new

if __name__ == "__main__":
    ingest(load_config())
