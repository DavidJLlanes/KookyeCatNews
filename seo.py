"""SEO: secciones temáticas, JSON-LD, sitemaps (con imágenes y Google News), RSS y utilidades de títulos/descripciones."""
import hashlib, html, json, os, re, time
from email.utils import formatdate

def e(s):
    return html.escape(str(s or ""), quote=True)

# --- secciones (clasificación determinista por palabras clave; no se inventa nada)
SECTIONS = {
    "nintendo": ("Nintendo", re.compile(r"\bnintendo\b|\bswitch(?: 2)?\b|\bzelda\b|\bmario\b|\bpok[eé]mon\b|\bkirby\b|\bsplatoon\b|\bmetroid\b", re.I),
                 "Todas las noticias de Nintendo, Switch y Switch 2: lanzamientos, anuncios, actualizaciones y rumores, contrastadas con varias fuentes."),
    "playstation": ("PlayStation", re.compile(r"\bplaystation\b|\bps[345]\b|\bps vr2\b|\bsony\b", re.I),
                    "Noticias de PlayStation y PS5: juegos, anuncios y actualizaciones de Sony, contrastadas con varias fuentes."),
    "xbox": ("Xbox", re.compile(r"\bxbox\b|\bgame pass\b", re.I),
             "Noticias de Xbox y Game Pass: juegos, anuncios y actualizaciones de Microsoft, contrastadas con varias fuentes."),
    "pc": ("PC", re.compile(r"\bsteam\b|\bpc\b|\bepic games\b|\bsteam deck\b", re.I),
           "Noticias de videojuegos en PC y Steam: lanzamientos, parches y novedades, contrastadas con varias fuentes."),
    "rumores": ("Rumores", None,
                "Rumores y filtraciones del mundo del videojuego, siempre marcados como tales y con las fuentes enlazadas."),
}
MIN_INDEX_GAME = 2     # un juego con 2 o más noticias tiene página indexable
MIN_INDEX = 3          # una sección con menos noticias se publica con noindex (contenido escaso)

def sections_of(s):
    text = f"{s['title']} {s['dek']} {s['body']}"
    out = [k for k, (_, rx, _) in SECTIONS.items() if rx is not None and rx.search(text)]
    if s["rumor"]:
        out.append("rumores")
    return out

# --- textos
def slugify(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60].strip("-")

def story_games(s):
    try:
        return [g for g in json.loads(s.get("games") or "[]") if isinstance(g, str) and slugify(g)]
    except ValueError:
        return []

def cut(text, n, ell="…"):
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= n:
        return text
    t = text[:n - len(ell)].rsplit(" ", 1)[0].rstrip(" ,;:.-")
    return t + ell

def title_tag(title, site):
    full = f"{title} | {site}"
    return full if len(full) <= 62 else cut(title, 66)

def asset_ver(path):
    try:
        return hashlib.md5(open(path, "rb").read()).hexdigest()[:8]
    except OSError:
        return "0"

def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts))

def iso_colon(ts):
    z = iso(ts)
    return z[:-2] + ":" + z[-2:]

def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"

# --- JSON-LD
def ld_home(cfg, base):
    org = {"@type": "Organization", "@id": base + "/#org", "name": cfg["site_name"], "url": base + "/",
           "logo": {"@type": "ImageObject", "url": f"{base}/assets/img/icon-512.png", "width": 512, "height": 512}}
    site = {"@type": "WebSite", "@id": base + "/#site", "url": base + "/", "name": cfg["site_name"], "inLanguage": "es-ES",
            "publisher": {"@id": base + "/#org"},
            "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": base + "/buscar/?q={search_term_string}"}, "query-input": "required name=search_term_string"}}
    return ld({"@context": "https://schema.org", "@graph": [org, site]})

def ld_article(cfg, base, s, url, pics, srcs, secs):
    words = len(s["body"].split())
    imgs = [f"{base}/media/{p['file']}" for p in pics] or [f"{base}/assets/img/og-image.png"]
    art = {"@type": "NewsArticle", "@id": url + "#article", "headline": cut(s["title"], 110), "description": cut(s["dek"], 200),
           "inLanguage": "es-ES", "datePublished": iso_colon(s["published_at"]), "dateModified": iso_colon(s["published_at"]),
           "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "image": imgs, "wordCount": words,
           "isAccessibleForFree": True, "author": {"@type": "Organization", "name": cfg["site_name"], "url": base + "/"},
           "publisher": {"@type": "Organization", "name": cfg["site_name"], "url": base + "/",
                         "logo": {"@type": "ImageObject", "url": f"{base}/assets/img/icon-512.png", "width": 512, "height": 512}},
           "citation": [x["url"] for x in srcs]}
    games = story_games(s)
    if games:
        art["about"] = [{"@type": "VideoGame", "name": g} for g in games]
    if secs:
        art["articleSection"] = SECTIONS[secs[0]][0]
        art["keywords"] = ", ".join(SECTIONS[k][0] for k in secs)
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Inicio", "item": base + "/"},
        {"@type": "ListItem", "position": 2, "name": "Noticias", "item": base + "/"},
        {"@type": "ListItem", "position": 3, "name": cut(s["title"], 80), "item": url}]}
    return ld({"@context": "https://schema.org", "@graph": [art, crumbs]})

def ld_list(cfg, base, name, url, stories):
    return ld({"@context": "https://schema.org", "@type": "CollectionPage", "name": name, "url": url, "inLanguage": "es-ES",
               "isPartOf": {"@id": base + "/#site"},
               "mainEntity": {"@type": "ItemList", "itemListElement": [
                   {"@type": "ListItem", "position": i, "url": f"{base}/noticias/{s['slug']}/"} for i, s in enumerate(stories[:20], 1)]}})

# --- sitemaps / RSS / robots
def sitemap(base, entries):
    """entries: [(loc, lastmod|None, [image urls])]"""
    rows = []
    for loc, last, imgs in entries:
        r = f"<url><loc>{e(loc)}</loc>" + (f"<lastmod>{last}</lastmod>" if last else "")
        r += "".join(f"<image:image><image:loc>{e(u)}</image:loc></image:image>" for u in imgs[:5])
        rows.append(r + "</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">' + "".join(rows) + "</urlset>")

def news_sitemap(cfg, base, stories, hours=48):
    cut_ts = time.time() - hours * 3600
    rows = "".join(
        f"<url><loc>{base}/noticias/{e(s['slug'])}/</loc><news:news><news:publication><news:name>{e(cfg['site_name'])}</news:name>"
        f"<news:language>es</news:language></news:publication><news:publication_date>{iso_colon(s['published_at'])}</news:publication_date>"
        f"<news:title>{e(s['title'])}</news:title></news:news></url>" for s in stories if s["published_at"] >= cut_ts)
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">{rows}</urlset>')

def rss(cfg, base, stories, media_dir):
    items = []
    for s in stories[:30]:
        pics = s.get("pics") or json.loads(s["images"] or "[]")
        enc = ""
        if pics:
            p = os.path.join(media_dir, pics[0]["file"])
            size = os.path.getsize(p) if os.path.exists(p) else 0
            enc = f'<enclosure url="{base}/media/{e(pics[0]["file"])}" length="{size}" type="image/webp"/>'
        cats = "".join(f"<category>{e(SECTIONS[k][0])}</category>" for k in sections_of(s))
        items.append(f"<item><title>{e(s['title'])}</title><link>{base}/noticias/{e(s['slug'])}/</link>"
                     f"<guid isPermaLink=\"true\">{base}/noticias/{e(s['slug'])}/</guid><description>{e(s['dek'])}</description>"
                     f"{cats}{enc}<pubDate>{formatdate(s['published_at'])}</pubDate></item>")
    last = formatdate(stories[0]["published_at"]) if stories else formatdate()
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<title>{e(cfg["site_name"])}</title><link>{base}/</link><description>Noticias de videojuegos en español</description>'
            f'<language>es-ES</language><lastBuildDate>{last}</lastBuildDate><atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>'
            + "".join(items) + "</channel></rss>")

def robots(base):
    return f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {base}/sitemap.xml\nSitemap: {base}/news-sitemap.xml\n"

# --- calidad SEO por noticia
def seo_title_of(s, site):
    t = (s.get("seo_title") or "").strip()
    return t if t else title_tag(s["title"], site)

def meta_of(s):
    m = re.sub(r"\s+", " ", s.get("meta") or "").strip()
    return m if 90 <= len(m) <= 160 else cut(s["dek"], 155)

def lint_story(s, site):
    """Lista de problemas SEO de una noticia (vacía = correcta)."""
    out = []
    t, m = seo_title_of(s, site), meta_of(s)
    if len(t) > 62: out.append(f"title largo ({len(t)})")
    if len(t) < 20: out.append(f"title corto ({len(t)})")
    if len(m) < 90: out.append(f"description corta ({len(m)})")
    if not s.get("seo_title"): out.append("sin seo_title propio (se usa el titular)")
    if not s.get("meta"): out.append("sin meta propia (se usa el subtítulo)")
    try:
        n = len(json.loads(s.get("images") or "[]"))
    except ValueError:
        n = 0
    if n < 2: out.append(f"{n} imagen(es)")
    if len(s["slug"]) > 70: out.append("slug largo")
    if len(s["body"].split()) < 100: out.append(f"texto corto ({len(s['body'].split())} palabras)")
    return out

def related(stories, s, n=3):
    """Noticias relacionadas: mismo juego (peso 3) > misma sección (2) > más recientes."""
    sg, ss = set(s.get("game_list") or []), set(s.get("secs") or [])
    sc = []
    for r in stories:
        if r["slug"] == s["slug"]:
            continue
        score = 3 * len(sg & set(r.get("game_list") or [])) + 2 * len(ss & set(r.get("secs") or []))
        sc.append((score, r["published_at"], r))
    sc.sort(key=lambda x: (-x[0], -x[1]))
    return [r for _, _, r in sc[:n]]
