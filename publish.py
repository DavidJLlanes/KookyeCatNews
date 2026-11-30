import html, json, os, shutil, time
from email.utils import formatdate
from db import connect, load_config
from pages import build_pages

CSS = r"""
@font-face{font-family:"Archivo";font-weight:800;font-display:swap;src:url(/assets/fonts/archivo-latin-800-normal.woff2) format("woff2")}
@font-face{font-family:"JetBrains Mono";font-weight:400;font-display:swap;src:url(/assets/fonts/jetbrains-mono-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"JetBrains Mono";font-weight:700;font-display:swap;src:url(/assets/fonts/jetbrains-mono-latin-700-normal.woff2) format("woff2")}
:root{--bg:#000;--panel:#090b10;--line:#182034;--fg:#eef2fb;--mut:#98a4bc;--blue:#0a6cff;--blue-d:#003a99;--cyan:#2fd0ff;--warn:#ffb020;--max:1120px;
 --head:"Archivo",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--body:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}html{color-scheme:dark;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:400 17px/1.75 var(--body);-webkit-font-smoothing:antialiased}
img,video{max-width:100%}a{color:var(--cyan)}a:hover{color:#fff}
.skip{position:absolute;left:-999px;top:0}.skip:focus{left:8px;top:8px;background:#fff;color:#000;padding:.5rem 1rem;z-index:100}
.wrap{max-width:var(--max);margin:0 auto;padding:0 1.25rem}
.mut{color:var(--mut)}
/* cabecera */
.site-head{position:sticky;top:0;z-index:50;background:rgba(0,0,0,.84);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.site-head .wrap{display:flex;align-items:center;gap:1rem;height:64px}
.brand{display:flex;align-items:center;gap:.65rem;color:#fff;text-decoration:none;font:800 1.2rem/1 var(--head);letter-spacing:-.01em;white-space:nowrap}
.brand img{height:42px;width:auto;display:block}.brand b{color:var(--blue)}
.nav{margin-left:auto;display:flex;gap:1.2rem;font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.08em}
.nav a{color:var(--mut);text-decoration:none}.nav a:hover{color:#fff}
@media(max-width:520px){.nav .opt{display:none}.brand{font-size:1.05rem}}
/* hero */
.hero{position:relative;isolation:isolate;overflow:hidden;background:#000;height:clamp(520px,82svh,780px);display:flex;align-items:flex-start;border-bottom:1px solid var(--line)}
.hero video,.hero .poster{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 50%;z-index:-2}
.hero::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,rgba(0,0,0,.80) 0%,rgba(0,0,0,.42) 34%,rgba(0,0,0,0) 60%,rgba(0,0,0,.6) 100%)}
.hero .copy{padding-top:clamp(1.4rem,6vh,3.5rem);text-align:center;margin:0 auto;max-width:34rem}
.eyebrow{font:700 .74rem var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--cyan)}
.hero h1{font:800 clamp(1.9rem,8vw,3rem)/1.04 var(--head);margin:.5rem 0 0;letter-spacing:-.02em;text-wrap:balance;text-shadow:0 2px 24px rgba(0,0,0,.7)}
.hero h1 b{color:var(--blue)}
@media(min-width:900px){
 /* el gato ocupa el 40-66 % central del plano: el texto vive en el tercio izquierdo */
 .hero .copy{margin:0;text-align:left;padding-left:5vw;max-width:30vw}
 .hero h1{font-size:clamp(1.9rem,3vw,3.2rem)}
}
.hero-bar{background:var(--panel);border-bottom:1px solid var(--line)}
.hero-bar .wrap{display:flex;flex-wrap:wrap;gap:.8rem 1.4rem;align-items:center;justify-content:space-between;padding-top:1rem;padding-bottom:1rem}
.hero-bar p{margin:0;color:var(--mut);font:400 .9rem/1.5 var(--mono)}
.btn{display:inline-block;background:var(--blue);color:#fff;padding:.7rem 1.1rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none;box-shadow:5px 5px 0 var(--blue-d);transition:transform .12s,box-shadow .12s}
.btn:hover{color:#fff;transform:translate(-2px,-2px);box-shadow:7px 7px 0 var(--blue-d)}
/* portada */
h1,h2,h3{font-family:var(--head);font-weight:800;letter-spacing:-.015em;line-height:1.1}
.sec-title{font:700 .78rem var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--mut);margin:2.4rem 0 1.1rem;display:flex;align-items:center;gap:.7rem}
.sec-title::after{content:"";flex:1;height:1px;background:var(--line)}
.grid{display:grid;gap:1.4rem;grid-template-columns:1fr;padding-bottom:3rem}
@media(min-width:760px){.grid{grid-template-columns:repeat(2,1fr)}.card.feat{grid-column:1/-1}}
.card{background:var(--panel);border:1px solid var(--line);padding:1.3rem 1.4rem 1.2rem;position:relative;transition:transform .12s,box-shadow .12s,border-color .12s}
.card:hover{transform:translate(-3px,-3px);box-shadow:6px 6px 0 var(--blue);border-color:var(--blue)}
.card h2{margin:.5rem 0 .6rem;font-size:1.28rem}.card.feat h2{font-size:clamp(1.6rem,3.2vw,2.3rem)}
.card h2 a{color:#fff;text-decoration:none}.card h2 a::after{content:"";position:absolute;inset:0}
.card p{margin:0;color:var(--mut);font-size:.98rem;line-height:1.6}
.meta{font:400 .74rem/1.4 var(--mono);color:var(--mut);display:flex;flex-wrap:wrap;gap:.35rem .9rem;align-items:center;text-transform:uppercase;letter-spacing:.05em}
.tag{display:inline-block;background:var(--warn);color:#000;padding:.05rem .45rem;font:700 .68rem var(--mono);letter-spacing:.08em;text-transform:uppercase;vertical-align:middle}
.empty{padding:3rem 0;color:var(--mut)}
/* imágenes */
.thumb{display:block;margin:-1.3rem -1.4rem 1rem;aspect-ratio:16/9;overflow:hidden;background:#05070b}
.thumb img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s}
.card:hover .thumb img{transform:scale(1.03)}
@media(min-width:760px){.card.feat{display:grid;grid-template-columns:1.15fr 1fr;gap:0 1.6rem;align-items:start}.card.feat .thumb{margin:-1.3rem 0 -1.2rem -1.4rem;height:calc(100% + 2.5rem);aspect-ratio:auto;min-height:260px;grid-row:1/4}}
figure.pic{margin:1.6rem 0}figure.pic img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#05070b}
figure.pic figcaption{font:400 .72rem/1.5 var(--mono);color:var(--mut);margin-top:.5rem;text-transform:uppercase;letter-spacing:.05em}
figure.pic figcaption a{color:var(--mut)}
.top{list-style:none;margin:0 0 .5rem;padding:0;display:grid;gap:.7rem}
.top a{display:grid;grid-template-columns:2.6rem 1fr auto;gap:1rem;align-items:center;background:var(--panel);border:1px solid var(--line);padding:.9rem 1.1rem;color:#fff;text-decoration:none;transition:transform .12s,box-shadow .12s,border-color .12s}
.top a:hover{transform:translate(-3px,-3px);box-shadow:5px 5px 0 var(--blue);border-color:var(--blue)}
.top .rk{font:800 1.7rem/1 var(--head);color:var(--blue)}.top .tt{font:800 1.05rem/1.25 var(--head)}
.top .sc{font:700 .72rem var(--mono);color:var(--mut);text-transform:uppercase;letter-spacing:.06em;white-space:nowrap}
@media(max-width:520px){.top a{grid-template-columns:2rem 1fr}.top .sc{grid-column:2}}
/* interacción */
.interact{margin:2rem 0 1rem;border-top:1px solid var(--line);padding-top:1.4rem}
.doc .interact h2{margin:0 0 .7rem;font:700 .78rem/1.4 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.react{display:flex;flex-wrap:wrap;gap:.6rem;margin-bottom:1.6rem}
.react button{background:var(--panel);color:var(--fg);border:1px solid var(--line);padding:.5rem .8rem;font:700 .85rem var(--mono);cursor:pointer;display:inline-flex;gap:.5rem;align-items:center;transition:transform .12s,box-shadow .12s,border-color .12s}
.react button:hover{border-color:var(--blue);transform:translate(-2px,-2px);box-shadow:4px 4px 0 var(--blue-d)}
.react button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);box-shadow:4px 4px 0 var(--blue-d)}
.react .e{font-size:1.1rem;line-height:1}.react b{font-weight:700;min-width:1ch}
.poll{border:1px solid var(--line);background:var(--panel);padding:1.1rem 1.2rem;margin-bottom:1.6rem}
.poll p{margin:0 0 .8rem;font:800 1.15rem/1.3 var(--head)}
.poll [data-opt]{position:relative;display:flex;justify-content:space-between;gap:1rem;width:100%;text-align:left;background:#05070b;color:var(--fg);border:1px solid var(--line);padding:.7rem .9rem;margin-top:.5rem;font:400 .92rem var(--body);cursor:pointer;overflow:hidden}
.poll [data-opt]:not(:disabled):hover{border-color:var(--blue)}
.poll [data-opt]:disabled{cursor:default;opacity:1}
.poll .bar{position:absolute;left:0;top:0;bottom:0;width:0;background:rgba(10,108,255,.35);transition:width .5s;z-index:0}
.poll [data-opt][aria-pressed=true]{border-color:var(--blue)}
.poll .lab,.poll .pct{position:relative;z-index:1}.poll .pct{font:700 .85rem var(--mono)}
.poll .total{margin:.6rem 0 0;font:400 .74rem var(--mono);color:var(--mut)}
.share{display:flex;flex-wrap:wrap;gap:.5rem .7rem;align-items:center}
.share a,.share button{background:transparent;color:var(--mut);border:1px solid var(--line);padding:.4rem .75rem;font:700 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none;cursor:pointer}
.share a:hover,.share button:hover{color:#fff;border-color:var(--blue)}
/* artículo y páginas */
.doc{max-width:740px;margin:0 auto;padding:2.4rem 1.25rem 3.5rem}
.doc h1{font-size:clamp(1.9rem,5vw,2.9rem);margin:.4rem 0 .9rem}
.doc .dek{font:400 1.18rem/1.55 var(--body);color:#cfd8ea;margin:0 0 1.1rem}
.doc h2{font-size:1.4rem;margin:2rem 0 .6rem}.doc h3{font-size:1.1rem;margin:1.6rem 0 .4rem}
.doc .body p{margin:0 0 1.15rem}.doc li{margin:.3rem 0}
.doc .big{font:700 1.2rem var(--mono)}
.cols{columns:2;column-gap:2rem;padding-left:1.2rem}@media(max-width:520px){.cols{columns:1}}
.crumbs{font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.08em}.crumbs a{color:var(--mut);text-decoration:none}.crumbs a:hover{color:#fff}
.srcbox{margin:2.2rem 0 1rem;border:1px solid var(--line);border-left:4px solid var(--blue);background:var(--panel);padding:1rem 1.2rem}
.srcbox h2{margin:0 0 .5rem;font:700 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.srcbox ul{margin:0;padding-left:1.1rem}
.note{font:400 .82rem/1.6 var(--mono);color:var(--mut)}
.note a{color:var(--cyan)}
/* pie */
.site-foot{border-top:1px solid var(--line);background:var(--panel);padding:2rem 0 2.4rem;margin-top:1rem}
.foot{display:flex;flex-wrap:wrap;gap:1.5rem 2.5rem;align-items:center;justify-content:space-between}
.foot img{height:56px;width:auto;display:block}
.foot nav{display:flex;flex-wrap:wrap;gap:.5rem 1.3rem;font:400 .8rem var(--mono)}.foot nav a{color:var(--mut);text-decoration:none}.foot nav a:hover{color:#fff}
.copy-line{margin:1.2rem 0 0;font:400 .74rem/1.6 var(--mono);color:#6d7893}
:focus-visible{outline:2px solid var(--cyan);outline-offset:3px}
@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""

def e(s):
    return html.escape(str(s or ""), quote=True)

def fecha(ts):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ts))

def head(cfg, title, desc, canonical, og_type="website", extra="", image=None):
    base = cfg["base_url"].rstrip("/")
    og_img = image or f"{base}/assets/img/og-image.png"
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#000000">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{e(cfg['site_name'])}" href="/feed.xml">
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/archivo-latin-800-normal.woff2" crossorigin>
<link rel="stylesheet" href="/style.css">
<meta property="og:site_name" content="{e(cfg['site_name'])}"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{og_img}"><meta property="og:locale" content="es_ES">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og_img}">{extra}</head><body>
<a class="skip" href="#main">Saltar al contenido</a>
<header class="site-head"><div class="wrap"><a class="brand" href="/" aria-label="{e(cfg['site_name'])}: inicio">
<img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="29" height="42" alt="">
<span>Kookye Cat <b>News</b></span></a>
<nav class="nav" aria-label="Principal"><a href="/">Noticias</a><a class="opt" href="/sobre-el-sitio/">Cómo funciona</a><a class="opt" href="/contacto/">Contacto</a></nav></div></header>
"""

def foot(cfg):
    year = time.strftime("%Y")
    return f"""<footer class="site-foot"><div class="wrap"><div class="foot">
<a href="/" aria-label="Inicio"><img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="38" height="56" alt="Kookye Cat" loading="lazy"></a>
<nav aria-label="Pie"><a href="/sobre-el-sitio/">Cómo funciona</a><a href="/correcciones/">Correcciones</a><a href="/contacto/">Contacto</a><a href="/aviso-legal/">Aviso legal</a><a href="/privacidad/">Privacidad</a><a href="/cookies/">Cookies</a><a href="/feed.xml">RSS</a></nav></div>
<p class="copy-line">© {year} {e(cfg['site_name'])}. Textos redactados con ayuda de IA a partir de fuentes enlazadas y sin revisión humana previa. Marcas y contenidos de terceros pertenecen a sus titulares.</p>
</div></footer></body></html>"""

REACTS = (("like", "👍", "Me gusta"), ("hype", "🔥", "Hype"), ("wow", "😮", "Sorpresa"), ("meh", "😐", "Meh"))

def interact_html(cfg, s, url):
    base = cfg["base_url"].rstrip("/")
    rx = "".join(f'<button type="button" data-kind="{k}" aria-pressed="false" aria-label="{e(n)}"><span class="e" aria-hidden="true">{em}</span>{e(n)} <b>0</b></button>'
                 for k, em, n in REACTS)
    poll = ""
    if s["poll"]:
        p = json.loads(s["poll"])
        opts = "".join(f'<button type="button" data-opt="{i}"><span class="bar"></span><span class="lab">{e(o)}</span><span class="pct"></span></button>'
                       for i, o in enumerate(p["options"]))
        poll = f'<div class="poll" role="group" aria-label="Encuesta"><p>{e(p["question"])}</p>{opts}<p class="total"></p></div>'
    from urllib.parse import quote
    u, t = quote(url, safe=""), quote(s["title"] + " — " + cfg["site_name"], safe="")
    share = (f'<div class="share"><span class="mut" style="font:400 .74rem var(--mono)">Compartir:</span>'
             f'<a href="https://wa.me/?text={t}%20{u}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
             f'<a href="https://twitter.com/intent/tweet?text={t}&url={u}" target="_blank" rel="noopener noreferrer">X</a>'
             f'<a href="https://t.me/share/url?url={u}&text={t}" target="_blank" rel="noopener noreferrer">Telegram</a>'
             f'<a href="https://bsky.app/intent/compose?text={t}%20{u}" target="_blank" rel="noopener noreferrer">Bluesky</a>'
             f'<button type="button" data-copy>Copiar enlace</button></div>')
    return (f'<section class="interact" id="interact" data-slug="{e(s["slug"])}" aria-label="Interacción">'
            f'<div id="live" hidden><h2>¿Qué te ha parecido?</h2><div class="react">{rx}</div>{poll}</div>{share}</section>')

def hero_script():
    # Respeta «reducir movimiento»: se queda el fotograma de portada y el vídeo no se reproduce.
    return """<script>(function(){var v=document.getElementById('hv');if(!v)return;
if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches){v.removeAttribute('autoplay');v.pause();}
else{var p=v.play();if(p&&p.catch)p.catch(function(){});}})();</script>"""

def top_voted(cfg, days=7, limit=3):
    """[(slug, puntos)] de las noticias con más reacciones+votos en los últimos `days` días (lee data/interact.db)."""
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    if not os.path.exists(path):
        return []
    import sqlite3
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - days * 86400))
    try:
        c = sqlite3.connect(path)
        rows = c.execute("SELECT slug, SUM(n) s FROM daily WHERE day>=? GROUP BY slug HAVING s>0 ORDER BY s DESC LIMIT ?",
                         (since, limit * 3)).fetchall()
        c.close()
    except sqlite3.Error:
        return []
    return rows

def copy_assets(out):
    src, dst = "assets", os.path.join(out, "assets")
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "src"]          # los originales no se publican
        rel = os.path.relpath(root, src)
        os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for fn in files:
            s, d = os.path.join(root, fn), os.path.join(dst, rel, fn)
            if not os.path.exists(d) or os.path.getsize(d) != os.path.getsize(s) or os.path.getmtime(d) < os.path.getmtime(s):
                shutil.copy2(s, d)
    shutil.copy2(os.path.join(src, "img", "favicon.ico"), os.path.join(out, "favicon.ico"))

def build(cfg):
    con = connect(cfg)
    out = cfg["output_dir"]
    base = cfg["base_url"].rstrip("/")
    stories = con.execute("SELECT * FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall()
    shutil.rmtree(os.path.join(out, "noticias"), ignore_errors=True)
    os.makedirs(os.path.join(out, "noticias"), exist_ok=True)
    with open(os.path.join(out, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    if os.path.isdir("assets"):
        copy_assets(out)
    media_src = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "images")
    media_dst = os.path.join(out, "media")
    os.makedirs(media_dst, exist_ok=True)
    used = set()

    # --- noticias
    cards = []
    for i, s in enumerate(stories):
        url = f"{base}/noticias/{s['slug']}/"
        srcs = json.loads(s["sources"])
        pics = json.loads(s["images"] or "[]")
        for p in pics:
            used.add(p["file"])
            if os.path.exists(os.path.join(media_src, p["file"])):
                shutil.copy2(os.path.join(media_src, p["file"]), os.path.join(media_dst, p["file"]))
        def fig(p, eager=False):
            return (f'<figure class="pic"><img src="/media/{e(p["file"])}" width="{p["w"]}" height="{p["h"]}" alt="{e(s["title"])}"'
                    f'{"" if eager else " loading=\"lazy\""}><figcaption>Imagen: <a href="{e(p["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(p["credit"])}</a></figcaption></figure>')
        paras = [f"<p>{e(p)}</p>" for p in s["body"].split("\n\n")]
        inline = pics[1:]
        for k, p in enumerate(inline):
            pos = min(2 + 2 * k, len(paras))
            paras.insert(pos + k, fig(p))
        body = (fig(pics[0], True) if pics else "") + "".join(paras)
        rumor = ' <span class="tag">Rumor</span>' if s["rumor"] else ""
        lis = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>'
                      f' <span class="mut">· {e(x["title"])}</span></li>' for x in srcs)
        iso = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(s["published_at"]))
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "NewsArticle", "headline": s["title"], "description": s["dek"],
            "inLanguage": "es", "datePublished": iso, "dateModified": iso, "mainEntityOfPage": url,
            "image": [f"{base}/media/{p['file']}" for p in pics] or [f"{base}/assets/img/og-image.png"],
            "publisher": {"@type": "Organization", "name": cfg["site_name"],
                          "logo": {"@type": "ImageObject", "url": f"{base}/assets/img/icon-512.png"}},
            "citation": [x["url"] for x in srcs]}, ensure_ascii=False).replace("</", "<\\/")
        article = (f'<main id="main" class="doc"><p class="crumbs"><a href="/">← Noticias</a></p>'
                   f'<article><div class="meta"><time datetime="{iso}">{fecha(s["published_at"])}</time>{rumor}</div>'
                   f'<h1>{e(s["title"])}</h1><p class="dek">{e(s["dek"])}</p><div class="body">{body}</div>'
                   f'{interact_html(cfg, s, url)}<aside class="srcbox"><h2>Fuentes</h2><ul>{lis}</ul></aside>'
                   f'<p class="note">Texto redactado con ayuda de IA a partir de las fuentes enlazadas y verificado automáticamente, sin revisión humana previa. '
                   f'¿Ves un error? <a href="/correcciones/">Avísanos</a>. <a href="/sobre-el-sitio/">Cómo funciona</a>.</p></article></main>')
        d = os.path.join(out, "noticias", s["slug"]); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(head(cfg, f"{s['title']} | {cfg['site_name']}", s["dek"], url, "article",
                         f'<script type="application/ld+json">{ld}</script>', image=(f"{base}/media/{pics[0]['file']}" if pics else None)) + article + '<script src="/assets/js/interact.js" defer></script>' + foot(cfg))
        n = len(srcs)
        thumb = f'<a class="thumb" href="/noticias/{e(s["slug"])}/" tabindex="-1" aria-hidden="true"><img src="/media/{e(pics[0]["file"])}" alt="" loading="{"eager" if i == 0 else "lazy"}"></a>' if pics else ""
        cards.append(f"""<article class="card{' feat' if i == 0 else ''}">{thumb}<div class="meta"><time datetime="{iso}">{fecha(s['published_at'])}</time>
<span>{n} fuente{'s' if n != 1 else ''}</span>{rumor}</div>
<h2><a href="/noticias/{e(s['slug'])}/">{e(s['title'])}</a></h2><p>{e(s['dek'])}</p></article>""")

    # --- portada
    grid = "".join(cards) or '<p class="empty">Aún no hay noticias. Vuelve en unos minutos.</p>'
    hero = f"""<section class="hero" aria-label="Presentación">
<video id="hv" class="poster" autoplay muted loop playsinline preload="metadata" poster="/assets/img/hero-poster.webp" aria-hidden="true" tabindex="-1">
<source src="/assets/video/hero.mp4" type="video/mp4"></video>
<div class="wrap" style="width:100%"><div class="copy"><span class="eyebrow">Noticias de videojuegos</span>
<h1>Lo que pasa en los videojuegos, <b>contado en español</b></h1></div></div></section>
<div class="hero-bar"><div class="wrap"><p>Cada historia, contrastada con varias fuentes y enlazada.</p><a class="btn" href="#noticias">Últimas noticias ↓</a></div></div>"""
    by = {s["slug"]: s for s in stories}
    tops = [(by[sl], n) for sl, n in top_voted(cfg) if sl in by][:3]
    top_html = ""
    if tops:
        li = "".join(f'<li><a href="/noticias/{e(s["slug"])}/"><span class="rk">{i}</span><span class="tt">{e(s["title"])}</span>'
                     f'<span class="sc">{n} {"voto" if n == 1 else "votos"}</span></a></li>' for i, (s, n) in enumerate(tops, 1))
        top_html = f'<h2 class="sec-title">Lo más votado · 7 días</h2><ol class="top">{li}</ol>'
    home = f'<main id="main">{hero}<div class="wrap">{top_html}<h2 class="sec-title" id="noticias">Últimas noticias</h2><div class="grid">{grid}</div></div></main>'
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(head(cfg, f"{cfg['site_name']} · Noticias de videojuegos en español",
                     "Noticias de videojuegos en español, contrastadas con varias fuentes y con enlace a cada una.", base + "/")
                + home + hero_script() + foot(cfg))

    # --- páginas estáticas
    pages, missing = build_pages(cfg)
    for slug, (title, content) in pages.items():
        d = os.path.join(out, slug); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(head(cfg, f"{title} | {cfg['site_name']}", title, f"{base}/{slug}/")
                    + f'<main id="main" class="doc"><p class="crumbs"><a href="/">← Noticias</a></p><h1>{e(title)}</h1><div class="body">{content}</div></main>'
                    + foot(cfg))
    if missing:
        print(f"[publish] AVISO: faltan datos legales en config.json → legal.{', legal.'.join(missing)} (las páginas muestran [PENDIENTE])")

    # --- sitemap, RSS, robots, manifest
    static = "".join(f"<url><loc>{base}/{s}/</loc></url>" for s in pages)
    urls = "".join(f"<url><loc>{base}/noticias/{e(s['slug'])}/</loc>"
                   f"<lastmod>{time.strftime('%Y-%m-%d', time.localtime(s['published_at']))}</lastmod></url>" for s in stories)
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{base}/</loc></url>{static}{urls}</urlset>')
    items = "".join(f"<item><title>{e(s['title'])}</title><link>{base}/noticias/{e(s['slug'])}/</link>"
                    f"<guid>{base}/noticias/{e(s['slug'])}/</guid><description>{e(s['dek'])}</description>"
                    f"<pubDate>{formatdate(s['published_at'])}</pubDate></item>" for s in stories[:30])
    with open(os.path.join(out, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(cfg["site_name"])}</title>'
                f'<link>{base}/</link><description>Noticias de videojuegos en español</description><language>es</language>{items}</channel></rss>')
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    with open(os.path.join(out, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump({"name": cfg["site_name"], "short_name": "Kookye News", "start_url": "/", "display": "standalone",
                   "background_color": "#000000", "theme_color": "#000000", "lang": "es",
                   "icons": [{"src": "/assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                             {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, f, ensure_ascii=False)
    print(f"[publish] {len(stories)} noticias en {out}/")

if __name__ == "__main__":
    build(load_config())
