import html, json, os, shutil, time
from email.utils import formatdate
from db import connect, load_config

CSS = """:root{--bg:#0f1115;--fg:#e8eaed;--mut:#9aa0a6;--acc:#7c5cff;--card:#171a21}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 system-ui,sans-serif}
a{color:var(--acc)}header,main,footer{max-width:760px;margin:0 auto;padding:1rem}
header a{color:var(--fg);font-weight:700;font-size:1.3rem;text-decoration:none}
.card{background:var(--card);border-radius:12px;padding:1rem 1.2rem;margin:1rem 0}
.card h2{margin:.2rem 0;font-size:1.2rem}.card h2 a{color:var(--fg);text-decoration:none}
.meta,.dek,footer{color:var(--mut);font-size:.9rem}.tag{background:#f5a623;color:#000;border-radius:4px;padding:0 .4rem;font-size:.75rem;margin-left:.4rem}
.src li{margin:.2rem 0}"""

def e(s):
    return html.escape(s or "", quote=True)

def fecha(ts):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ts))

def page(cfg, title, desc, canonical, body, extra_head=""):
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}"><link rel="stylesheet" href="/style.css">
<link rel="alternate" type="application/rss+xml" href="/feed.xml">{extra_head}</head><body>
<header><a href="/">{e(cfg['site_name'])}</a></header><main>{body}</main>
<footer>Contenido redactado con ayuda de IA a partir de fuentes enlazadas en cada noticia y revisado
automáticamente. Si encuentras un error, escríbenos para corregirlo o retirarlo.</footer></body></html>"""

def build(cfg):
    con = connect(cfg)
    out = cfg["output_dir"]
    base = cfg["base_url"].rstrip("/")
    stories = con.execute(
        "SELECT * FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall()
    # limpiar y regenerar (el estado vive en la BD, no en el HTML)
    shutil.rmtree(os.path.join(out, "noticias"), ignore_errors=True)
    os.makedirs(os.path.join(out, "noticias"), exist_ok=True)
    with open(os.path.join(out, "style.css"), "w") as f:
        f.write(CSS)

    cards = []
    for s in stories:
        url = f"{base}/noticias/{s['slug']}/"
        srcs = json.loads(s["sources"])
        body = "".join(f"<p>{e(p)}</p>" for p in s["body"].split("\n\n"))
        rumor = '<span class="tag">Rumor</span>' if s["rumor"] else ""
        lis = "".join(f'<li><a href="{e(x["url"])}" rel="nofollow noopener">{e(x["name"])}: {e(x["title"])}</a></li>' for x in srcs)
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "NewsArticle",
            "headline": s["title"], "description": s["dek"], "inLanguage": "es",
            "datePublished": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(s["published_at"])),
            "mainEntityOfPage": url, "publisher": {"@type": "Organization", "name": cfg["site_name"]},
            "citation": [x["url"] for x in srcs]}, ensure_ascii=False)
        article = (f"<article><h1>{e(s['title'])}{rumor}</h1><p class='dek'>{e(s['dek'])}</p>"
                   f"<p class='meta'>{fecha(s['published_at'])}</p>{body}"
                   f"<h3>Fuentes</h3><ul class='src'>{lis}</ul></article>")
        d = os.path.join(out, "noticias", s["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(cfg, f"{s['title']} | {cfg['site_name']}", s["dek"], url, article,
                         f'<script type="application/ld+json">{ld}</script>'))
        cards.append(f"<div class='card'><h2><a href='/noticias/{e(s['slug'])}/'>{e(s['title'])}</a>{rumor}</h2>"
                     f"<div class='meta'>{fecha(s['published_at'])}</div><div class='dek'>{e(s['dek'])}</div></div>")

    idx = "".join(cards) or "<p>Aún no hay noticias.</p>"
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(cfg, f"{cfg['site_name']} · Noticias de videojuegos",
                     "Noticias de videojuegos contrastadas con varias fuentes.", base + "/", idx))

    urls = "".join(f"<url><loc>{base}/noticias/{e(s['slug'])}/</loc>"
                   f"<lastmod>{time.strftime('%Y-%m-%d', time.localtime(s['published_at']))}</lastmod></url>"
                   for s in stories)
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f'<url><loc>{base}/</loc></url>{urls}</urlset>')
    items = "".join(f"<item><title>{e(s['title'])}</title><link>{base}/noticias/{e(s['slug'])}/</link>"
                    f"<guid>{base}/noticias/{e(s['slug'])}/</guid><description>{e(s['dek'])}</description>"
                    f"<pubDate>{formatdate(s['published_at'])}</pubDate></item>" for s in stories[:30])
    with open(os.path.join(out, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(cfg["site_name"])}</title>'
                f'<link>{base}/</link><description>Noticias de videojuegos</description>{items}</channel></rss>')
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    print(f"[publish] {len(stories)} noticias en {out}/")

if __name__ == "__main__":
    build(load_config())
