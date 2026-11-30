import html, json, os, shutil, time
from email.utils import formatdate
from db import connect, load_config
from pages import build_pages
import seo, indexnow
from seo import SECTIONS, sections_of, cut, title_tag, asset_ver, ld_home, ld_article, ld_list, iso, iso_colon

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
.chips{display:flex;flex-wrap:wrap;gap:.5rem;margin:0}
.chip{display:inline-block;border:1px solid var(--line);color:var(--mut);padding:.3rem .7rem;font:700 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none}
.chip:hover{color:#fff;border-color:var(--blue)}
.sections{padding:1rem 0 0}
.pager{display:flex;justify-content:space-between;gap:1rem;padding:0 0 3rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em}
.pager a{color:var(--cyan);text-decoration:none}.pager .off{color:#445}
.more{padding:0 0 3rem}
.related{margin:2.2rem 0 1rem}.related h2{margin:0 0 .6rem;font:700 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.related ul{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.related a{display:block;border:1px solid var(--line);background:var(--panel);padding:.7rem 1rem;color:#fff;text-decoration:none;font:800 1rem/1.3 var(--head)}
.related a:hover{border-color:var(--blue)}
.intro{max-width:46rem;color:var(--mut);margin:.2rem 0 0}
.lead-title{font:800 clamp(1.8rem,5vw,2.8rem)/1.1 var(--head);margin:1.6rem 0 .4rem;letter-spacing:-.02em}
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


import hashlib, re
MIN_INDEX = seo.MIN_INDEX

def asset_ver_of(text):
    return hashlib.md5(text.encode()).hexdigest()[:8]

def e(s):
    return html.escape(str(s or ""), quote=True)

def fecha(ts):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ts))

ROBOTS_OK = "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"

def head(cfg, title, desc, canonical, og_type="website", extra="", image=None, robots=ROBOTS_OK, img_wh=None,
         prev=None, next_=None, published=None, preload=None, css_v="0"):
    base = cfg["base_url"].rstrip("/")
    og_img = image or f"{base}/assets/img/og-image.png"
    w, h = img_wh or ((1200, 630) if not image else (None, None))
    dims = (f'<meta property="og:image:width" content="{w}"><meta property="og:image:height" content="{h}">' if w else "")
    art = f'<meta property="article:published_time" content="{published}">' if published else ""
    links = (f'<link rel="prev" href="{e(prev)}">' if prev else "") + (f'<link rel="next" href="{e(next_)}">' if next_ else "")
    pre = preload or ""
    verif = "".join(f'<meta name="{n}" content="{e(cfg[k])}">' for k, n in (("google_site_verification", "google-site-verification"), ("bing_site_verification", "msvalidate.01")) if cfg.get(k))
    return f"""<!doctype html><html lang="es-ES"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#000000">{verif}
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{e(canonical)}"><link rel="alternate" hreflang="es" href="{e(canonical)}"><link rel="alternate" hreflang="x-default" href="{e(canonical)}">{links}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{e(cfg['site_name'])}" href="/feed.xml">
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/archivo-latin-800-normal.woff2" crossorigin>{pre}
<link rel="stylesheet" href="/style.css?v={css_v}">
<meta property="og:site_name" content="{e(cfg['site_name'])}"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{og_img}">{dims}<meta property="og:locale" content="es_ES">{art}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{og_img}">{extra}</head><body>
<a class="skip" href="#main">Saltar al contenido</a>
<header class="site-head"><div class="wrap"><a class="brand" href="/" aria-label="{e(cfg['site_name'])}: inicio">
<img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="29" height="42" alt="">
<span>Kookye Cat <b>News</b></span></a>
<nav class="nav" aria-label="Principal"><a href="/">Noticias</a><a class="opt" href="/sobre-el-sitio/">Cómo funciona</a><a class="opt" href="/contacto/">Contacto</a></nav></div></header>
"""

def foot(cfg, secs=()):
    year = time.strftime("%Y")
    sec = "".join(f'<a href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in secs)
    return f"""<footer class="site-foot"><div class="wrap"><div class="foot">
<a href="/" aria-label="Inicio"><img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="38" height="56" alt="Kookye Cat" loading="lazy"></a>
<nav aria-label="Secciones">{sec}</nav>
<nav aria-label="Pie"><a href="/sobre-el-sitio/">Cómo funciona</a><a href="/correcciones/">Correcciones</a><a href="/contacto/">Contacto</a><a href="/aviso-legal/">Aviso legal</a><a href="/privacidad/">Privacidad</a><a href="/cookies/">Cookies</a><a href="/feed.xml">RSS</a></nav></div>
<p class="copy-line">© {year} {e(cfg['site_name'])}. Textos redactados con ayuda de IA a partir de fuentes enlazadas y sin revisión humana previa. Marcas y contenidos de terceros pertenecen a sus titulares.</p>
</div></footer></body></html>"""

REACTS = (("like", "👍", "Me gusta"), ("hype", "🔥", "Hype"), ("wow", "😮", "Sorpresa"), ("meh", "😐", "Meh"), ("angry", "😡", "Enfado"))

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
    # El póster pinta primero (es el LCP); el vídeo se pide cuando la página ha cargado y se omite con «reducir movimiento»
    # o «ahorro de datos». Si no hay JS, queda el póster.
    return """<script>(function(){var v=document.getElementById('hv');if(!v)return;
var c=navigator.connection||{};
if((window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)||c.saveData||/2g/.test(c.effectiveType||''))return;
function go(){v.src=v.dataset.src;v.load();var p=v.play();if(p&&p.catch)p.catch(function(){});}
if(document.readyState==='complete')setTimeout(go,200);else addEventListener('load',function(){setTimeout(go,200);});})();</script>"""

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

def card(s, i, pics, big=False, eager=False):
    srcs = json.loads(s["sources"]); n = len(srcs)
    rumor = ' <span class="tag">Rumor</span>' if s["rumor"] else ""
    thumb = (f'<a class="thumb" href="/noticias/{e(s["slug"])}/" tabindex="-1" aria-hidden="true"><img src="/media/{e(pics[0]["file"])}" '
             f'width="{pics[0]["w"]}" height="{pics[0]["h"]}" alt="" loading="{"eager" if eager else "lazy"}" decoding="async"></a>') if pics else ""
    return (f'<article class="card{" feat" if big else ""}">{thumb}<div class="meta"><time datetime="{iso(s["published_at"])}">{fecha(s["published_at"])}</time>'
            f'<span>{n} fuente{"s" if n != 1 else ""}</span>{rumor}</div>'
            f'<h2><a href="/noticias/{e(s["slug"])}/">{e(s["title"])}</a></h2><p>{e(s["dek"])}</p></article>')

def pager_html(pg, n, prev, nxt):
    if n <= 1:
        return ""
    return ('<nav class="pager" aria-label="Paginación">' +
            (f'<a href="{prev}" rel="prev">← Más recientes</a>' if prev else '<span class="off">← Más recientes</span>') +
            f'<span class="mut">Página {pg} de {n}</span>' +
            (f'<a href="{nxt}" rel="next">Más antiguas →</a>' if nxt else '<span class="off">Más antiguas →</span>') + "</nav>")

def write(out, rel, content):
    d = os.path.join(out, rel); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
        f.write(content)

def build(cfg):
    con = connect(cfg)
    out = cfg["output_dir"]
    base = cfg["base_url"].rstrip("/")
    per_page = min(cfg.get("per_page", 20), 20)   # tope duro: nunca más de 20 noticias por pantalla
    stories = [dict(r) for r in con.execute("SELECT * FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall()]
    for d in ("noticias", "archivo", "pagina", "juegos") + tuple(SECTIONS):
        shutil.rmtree(os.path.join(out, d), ignore_errors=True)
    os.makedirs(os.path.join(out, "noticias"), exist_ok=True)
    css_v = asset_ver_of(CSS)
    with open(os.path.join(out, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    if os.path.isdir("assets"):
        copy_assets(out)
    media_src = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "images")
    media_dst = os.path.join(out, "media")
    os.makedirs(media_dst, exist_ok=True)
    used = set()
    js_v = seo.asset_ver("assets/js/interact.js")

    # clasificar y preparar
    for s in stories:
        s["pics"] = json.loads(s["images"] or "[]")
        s["secs"] = sections_of(s)
        for k, p in enumerate(s["pics"], 1):          # nombre descriptivo: <slug>-<n>-<hash>.webp (SEO de imágenes)
            src = p["file"]
            p["file"] = f"{s['slug'][:50].strip('-')}-{k}-{src[:6]}.webp"
            used.add(p["file"])
            if os.path.exists(os.path.join(media_src, src)):
                shutil.copy2(os.path.join(media_src, src), os.path.join(media_dst, p["file"]))
    for fn in os.listdir(media_dst):                  # imágenes de noticias retiradas
        if fn not in used:
            os.remove(os.path.join(media_dst, fn))
    game_map = {}
    for s in stories:
        s["game_list"] = seo.story_games(s)
        for g in s["game_list"]:
            game_map.setdefault(seo.slugify(g), {"names": [], "stories": []})
            game_map[seo.slugify(g)]["names"].append(g)
            if s not in game_map[seo.slugify(g)]["stories"]:
                game_map[seo.slugify(g)]["stories"].append(s)
    for k, v in game_map.items():
        v["name"] = max(set(v["names"]), key=v["names"].count)
    game_ok = {k: v for k, v in game_map.items() if len(v["stories"]) >= seo.MIN_INDEX_GAME}
    by_sec = {k: [s for s in stories if k in s["secs"]] for k in SECTIONS}
    live_secs = [k for k in SECTIONS if by_sec[k]]

    # --- noticias
    for s in stories:
        url = f"{base}/noticias/{s['slug']}/"
        srcs = json.loads(s["sources"]); pics = s["pics"]
        def fig(p, k, eager=False):
            alt = s["title"] if k == 0 else f"Imagen de {p['credit']} sobre: {cut(s['title'], 90)}"
            lazy = ' fetchpriority="high" decoding="async"' if eager else ' loading="lazy" decoding="async"'
            return (f'<figure class="pic"><img src="/media/{e(p["file"])}" width="{p["w"]}" height="{p["h"]}" alt="{e(alt)}"{lazy}>'
                    f'<figcaption>Imagen: <a href="{e(p["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(p["credit"])}</a></figcaption></figure>')
        linked = set()
        def autolink(t):
            """Enlaza la primera mención de cada juego con página propia (enlazado interno)."""
            t = e(t)
            for g in s["game_list"]:
                gs = seo.slugify(g)
                if gs in game_ok and gs not in linked:
                    m = re.search(r"(?<![\w>])" + re.escape(e(g)) + r"(?![\w])", t)
                    if m:
                        t = t[:m.start()] + f'<a href="/juegos/{gs}/">{m.group(0)}</a>' + t[m.end():]
                        linked.add(gs)
            return t
        paras = [f"<p>{autolink(p)}</p>" for p in s["body"].split("\n\n")]
        for k, p in enumerate(pics[1:], 1):
            paras.insert(min(2 + 2 * (k - 1), len(paras)) + (k - 1), fig(p, k))
        body = (fig(pics[0], 0, True) if pics else "") + "".join(paras)
        rumor = ' <span class="tag">Rumor</span>' if s["rumor"] else ""
        chips = "".join(f'<a class="chip" href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in s["secs"]) + "".join(
            f'<a class="chip" href="/juegos/{seo.slugify(g)}/">{e(game_ok[seo.slugify(g)]["name"])}</a>' for g in s["game_list"] if seo.slugify(g) in game_ok)
        lis = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>'
                      f' <span class="mut">· {e(x["title"])}</span></li>' for x in srcs)
        rel = seo.related(stories, s)
        related = (f'<nav class="related" aria-label="Más noticias"><h2>Más noticias</h2><ul>' +
                   "".join(f'<li><a href="/noticias/{e(r["slug"])}/">{e(r["title"])}</a></li>' for r in rel) + "</ul></nav>") if rel else ""
        article = (f'<main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p>'
                   f'<article><div class="meta"><time datetime="{iso(s["published_at"])}">{fecha(s["published_at"])}</time>{rumor}</div>'
                   f'<h1>{e(s["title"])}</h1><p class="dek">{e(s["dek"])}</p><div class="body">{body}</div>'
                   + (f'<p class="chips" style="margin-top:1.2rem">{chips}</p>' if chips else "") +
                   f'{interact_html(cfg, s, url)}<aside class="srcbox"><h2>Fuentes</h2><ul>{lis}</ul></aside>'
                   f'<p class="note">Texto redactado con ayuda de IA a partir de las fuentes enlazadas y verificado automáticamente, sin revisión humana previa. '
                   f'¿Ves un error? <a href="/correcciones/">Avísanos</a>. <a href="/sobre-el-sitio/">Cómo funciona</a>.</p></article>{related}</main>')
        first = pics[0] if pics else None
        pre = (f'<link rel="preload" as="image" href="/media/{first["file"]}" fetchpriority="high">' if first else "")
        write(out, f"noticias/{s['slug']}",
              head(cfg, seo.seo_title_of(s, cfg["site_name"]), seo.meta_of(s), url, "article",
                   seo.ld_article(cfg, base, s, url, pics, srcs, s["secs"]) + "".join(
                       f'<meta property="article:section" content="{e(SECTIONS[k][0])}">' for k in s["secs"][:1]) + "".join(
                       f'<meta property="article:tag" content="{e(t)}">' for t in ([SECTIONS[k][0] for k in s["secs"]] + s["game_list"])),
                   image=(f"{base}/media/{first['file']}" if first else None), img_wh=((first["w"], first["h"]) if first else None),
                   published=iso_colon(s["published_at"]), preload=pre, css_v=css_v)
              + article + f'<script src="/assets/js/interact.js?v={js_v}" defer></script>' + foot(cfg, live_secs))

    # --- portada
    home_n = per_page
    cards = [card(s, i, s["pics"], big=(i == 0), eager=(i == 0)) for i, s in enumerate(stories[:home_n])]
    grid = "".join(cards) or '<p class="empty">Aún no hay noticias. Vuelve en unos minutos.</p>'
    hero = f"""<section class="hero" aria-label="Presentación">
<video id="hv" class="poster" muted loop playsinline preload="none" poster="/assets/img/hero-poster.webp" aria-hidden="true" tabindex="-1" data-src="/assets/video/hero.mp4"></video>
<div class="wrap" style="width:100%"><div class="copy"><span class="eyebrow">Noticias de videojuegos</span>
<h2 class="h1like">Lo que pasa en los videojuegos, <b>contado en español</b></h2></div></div></section>
<div class="hero-bar"><div class="wrap"><p>Cada historia, contrastada con varias fuentes y enlazada.</p><a class="btn" href="#noticias">Últimas noticias ↓</a></div></div>"""
    by = {s["slug"]: s for s in stories}
    tops = [(by[sl], n) for sl, n in top_voted(cfg) if sl in by][:3]
    top_html = ""
    if tops:
        li = "".join(f'<li><a href="/noticias/{e(s["slug"])}/"><span class="rk">{i}</span><span class="tt">{e(s["title"])}</span>'
                     f'<span class="sc">{n} {"voto" if n == 1 else "votos"}</span></a></li>' for i, (s, n) in enumerate(tops, 1))
        top_html = f'<h2 class="sec-title">Lo más votado · 7 días</h2><ol class="top">{li}</ol>'
    sec_html = ("<p class=\"chips sections\">" + "".join(f'<a class="chip" href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in live_secs)
                + ('<a class="chip" href="/juegos/">Juegos</a>' if game_ok else "") + "</p>") if (live_secs or game_ok) else ""
    total_pages = max(1, -(-len(stories) // per_page))
    more = pager_html(1, total_pages, None, f"{base}/pagina/2/" if total_pages > 1 else None)
    home = (f'<main id="main">{hero}<div class="wrap">{sec_html}{top_html}<h2 class="sec-title" id="noticias">Últimas noticias</h2>'
            f'<div class="grid">{grid}</div>{more}</div></main>')
    home_desc = "Noticias de videojuegos en español: Nintendo, PlayStation, Xbox y PC. Cada historia contrastada con varias fuentes y con enlace a todas."
    write(out, "", head(cfg, f"{cfg['site_name']}: noticias de videojuegos en español", home_desc, base + "/",
                        extra=ld_home(cfg, base), next_=(f"{base}/pagina/2/" if total_pages > 1 else None), preload='<link rel="preload" as="image" href="/assets/img/hero-poster.webp" fetchpriority="high">', css_v=css_v)
          + home + hero_script() + foot(cfg, live_secs))
    # La portada debe tener un único <h1>: se promociona el titular del hero
    p = os.path.join(out, "index.html")
    t = open(p, encoding="utf-8").read().replace('<h2 class="h1like">', '<h1>').replace('contado en español</b></h2>', 'contado en español</b></h1>')
    open(p, "w", encoding="utf-8").write(t)

    # --- archivo paginado y secciones
    def listing(slug_base, title, h1, intro, items, canonical_base, noindex=False, schema=True, first_url=None, skip_first=False):
        pages_n = max(1, -(-len(items) // per_page))
        first_url = first_url or f"{canonical_base}/"
        for pg in range(2 if skip_first else 1, pages_n + 1):
            chunk = items[(pg - 1) * per_page: pg * per_page]
            rel = slug_base if pg == 1 else f"{slug_base}/{pg}"
            url = first_url if pg == 1 else f"{canonical_base}/{pg}/"
            prev = (first_url if pg == 2 else f"{canonical_base}/{pg-1}/") if pg > 1 else None
            nxt = f"{canonical_base}/{pg+1}/" if pg < pages_n else None
            ttl = title if pg == 1 else f"{title} · página {pg}"
            grid = "".join(card(s, i, s["pics"], eager=(i < 2)) for i, s in enumerate(chunk)) or '<p class="empty">Aún no hay noticias en esta sección.</p>'
            body = (f'<main id="main"><div class="wrap"><p class="crumbs" style="margin-top:1.6rem"><a href="/">Inicio</a> / {e(h1)}</p>'
                    f'<h1 class="lead-title">{e(h1)}{"" if pg == 1 else f" · página {pg}"}</h1><p class="intro">{e(intro)}</p>'
                    f'<div class="grid" style="margin-top:1.6rem">{grid}</div>{pager_html(pg, pages_n, prev, nxt)}</div></main>')
            write(out, rel, head(cfg, title_tag(ttl, cfg["site_name"]), cut(intro, 140) + ("" if pg == 1 else f" Página {pg}."), url,
                                 extra=(ld_list(cfg, base, h1, url, chunk) if schema and chunk else ""),
                                 robots=("noindex,follow" if noindex else ROBOTS_OK), prev=prev, next_=nxt, css_v=css_v)
                  + body + foot(cfg, live_secs))
        return pages_n
    arch_pages = listing("pagina", "Noticias de videojuegos", "Noticias de videojuegos",
                         "Noticias de videojuegos en español, de la más reciente a la más antigua.", stories, f"{base}/pagina",
                         first_url=base + "/", skip_first=True)
    indexable_secs = []
    for k in live_secs:
        name, _, intro = SECTIONS[k]
        thin = len(by_sec[k]) < MIN_INDEX
        listing(k, f"Noticias de {name}" if k != "rumores" else "Rumores de videojuegos", f"Noticias de {name}" if k != "rumores" else "Rumores de videojuegos",
                intro, by_sec[k], f"{base}/{k}", noindex=thin)
        if not thin:
            indexable_secs.append(k)

    # --- juegos
    for gs, v in game_ok.items():
        listing(f"juegos/{gs}", f"Noticias de {v['name']}", f"Noticias de {v['name']}",
                f"Todas las noticias sobre {v['name']} publicadas en Kookye Cat News, de la más reciente a la más antigua, contrastadas con varias fuentes.",
                v["stories"], f"{base}/juegos/{gs}")
    for gs, v in game_map.items():
        if gs not in game_ok:      # una sola noticia: la página existe pero no se indexa
            listing(f"juegos/{gs}", f"Noticias de {v['name']}", f"Noticias de {v['name']}",
                    f"Noticias sobre {v['name']} en Kookye Cat News.", v["stories"], f"{base}/juegos/{gs}", noindex=True)
    if game_ok:
        gl = sorted(game_ok.items(), key=lambda kv: (-len(kv[1]["stories"]), kv[1]["name"].lower()))
        chips = "".join(f'<a class="chip" href="/juegos/{k}/">{e(v["name"])} · {len(v["stories"])}</a>' for k, v in gl)
        write(out, "juegos", head(cfg, title_tag("Juegos", cfg["site_name"]), "Todos los videojuegos de los que hablamos, con sus últimas noticias contrastadas con varias fuentes.", f"{base}/juegos/", css_v=css_v)
              + f'<main id="main"><div class="wrap"><p class="crumbs" style="margin-top:1.6rem"><a href="/">Inicio</a> / Juegos</p><h1 class="lead-title">Juegos</h1>'
                f'<p class="intro">Los videojuegos y sagas de los que más hablamos, con todas sus noticias.</p><p class="chips" style="margin:1.4rem 0 3rem">{chips}</p></div></main>'
              + foot(cfg, live_secs))

    # --- páginas estáticas y 404
    pages, missing = build_pages(cfg)
    for slug, (title, content) in pages.items():
        write(out, slug, head(cfg, title_tag(title, cfg["site_name"]), cut(re.sub(r"<[^>]+>", " ", content), 155), f"{base}/{slug}/", css_v=css_v)
              + f'<main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p><h1>{e(title)}</h1><div class="body">{content}</div></main>'
              + foot(cfg, live_secs))
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
        f.write(head(cfg, f"Página no encontrada | {cfg['site_name']}", "La página que buscas no existe o ha sido retirada.", base + "/404.html",
                     robots="noindex,follow", css_v=css_v)
                + '<main id="main" class="doc"><h1>No hemos encontrado esa página</h1><p>Puede que la noticia se haya retirado o que el enlace esté mal escrito.</p>'
                  '<p><a class="btn" href="/">Ir a la portada</a></p></main>' + foot(cfg, live_secs))
    if missing:
        print(f"[publish] AVISO: faltan datos obligatorios en config.json → legal.{', legal.'.join(missing)}")

    # --- sitemaps, RSS, robots, manifest
    ent = [(base + "/", time.strftime("%Y-%m-%d", time.localtime(stories[0]["published_at"])) if stories else None, [])]
    ent += [(f"{base}/pagina/{n}/", None, []) for n in range(2, arch_pages + 1)]
    ent += [(f"{base}/{k}/", time.strftime("%Y-%m-%d", time.localtime(by_sec[k][0]["published_at"])), []) for k in indexable_secs]
    ent += [(f"{base}/juegos/", None, [])] if game_ok else []
    ent += [(f"{base}/juegos/{k}/", time.strftime("%Y-%m-%d", time.localtime(v["stories"][0]["published_at"])), []) for k, v in game_ok.items()]
    ent += [(f"{base}/{sl}/", None, []) for sl in pages]
    ent += [(f"{base}/noticias/{s['slug']}/", time.strftime("%Y-%m-%d", time.localtime(s["published_at"])),
             [f"{base}/media/{p['file']}" for p in s["pics"]]) for s in stories]
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(seo.sitemap(base, ent))
    with open(os.path.join(out, "news-sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(seo.news_sitemap(cfg, base, stories))
    with open(os.path.join(out, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(seo.rss(cfg, base, stories, media_dst))
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write(seo.robots(base))
    with open(os.path.join(out, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump({"name": cfg["site_name"], "short_name": "Kookye News", "start_url": "/", "display": "standalone",
                   "background_color": "#000000", "theme_color": "#000000", "lang": "es",
                   "icons": [{"src": "/assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                             {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, f, ensure_ascii=False)
    indexnow.submit_new(cfg, base, [f"{base}/noticias/{s['slug']}/" for s in stories[:100]] + ([base + "/"] if stories else []), out)
    print(f"[publish] {len(stories)} noticias, {len(live_secs)} secciones ({len(indexable_secs)} indexables) en {out}/")

if __name__ == "__main__":
    build(load_config())
