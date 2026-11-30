#!/usr/bin/env python3
"""Auditoría estática del HTML generado: uso `python3 tests/seo_check.py public`. Sale con código 1 si hay errores."""
import json, os, re, sys, xml.dom.minidom
from html.parser import HTMLParser
out = sys.argv[1] if len(sys.argv) > 1 else "public"
base = None
errs, warns = [], []

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.t = ""; s.in_title = False; s.h1 = 0; s.m = {}; s.links = []; s.imgs = []; s.ld = []; s.canon = None; s.in_ld = False; s.lang = None; s.hl = 0
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "html": s.lang = a.get("lang")
        if tag == "title": s.in_title = True
        if tag == "h1": s.h1 += 1
        if tag == "meta" and (a.get("name") or a.get("property")): s.m[a.get("name") or a.get("property")] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical": s.canon = a.get("href")
        if tag == "a" and a.get("href"): s.links.append(a["href"])
        if tag == "img": s.imgs.append(a)
        if tag == "script" and a.get("type") == "application/ld+json": s.in_ld = True; s.ld.append("")
    def handle_endtag(s, tag):
        if tag == "title": s.in_title = False
        if tag == "script": s.in_ld = False
    def handle_data(s, d):
        if s.in_title: s.t += d
        if s.in_ld: s.ld[-1] += d

def url_to_path(u):
    p = re.sub(r"^https?://[^/]+", "", u).split("#")[0].split("?")[0]
    f = os.path.join(out, p.lstrip("/"))
    return os.path.join(f, "index.html") if os.path.isdir(f) or p.endswith("/") else f

pages = []
for root, _, files in os.walk(out):
    for fn in files:
        if fn.endswith(".html"):
            pages.append(os.path.join(root, fn))
titles, descs = {}, {}
for pth in sorted(pages):
    rel = os.path.relpath(pth, out)
    p = P(); p.feed(open(pth, encoding="utf-8").read())
    robots = p.m.get("robots", "")
    if p.lang != "es-ES": errs.append(f"{rel}: lang={p.lang}")
    if not (10 <= len(p.t) <= 70): warns.append(f"{rel}: <title> de {len(p.t)} caracteres")
    d = p.m.get("description", "")
    if not (50 <= len(d) <= 160) and rel != "404.html": warns.append(f"{rel}: description de {len(d)} caracteres")
    if p.h1 != 1: errs.append(f"{rel}: {p.h1} h1")
    if not p.canon: errs.append(f"{rel}: sin canonical")
    if "noindex" not in robots:
        titles.setdefault(p.t, []).append(rel); descs.setdefault(d, []).append(rel)
    for k in ("og:title", "og:description", "og:image", "twitter:card"):
        if not p.m.get(k): errs.append(f"{rel}: falta {k}")
    for i in p.imgs:
        if "alt" not in i: errs.append(f"{rel}: img sin alt {i.get('src')}")
        if not (i.get("width") and i.get("height")) and not i.get("src", "").startswith("data:"): warns.append(f"{rel}: img sin width/height {i.get('src')}")
    for raw in p.ld:
        try: json.loads(raw)
        except Exception as ex: errs.append(f"{rel}: JSON-LD inválido ({ex})")
    for l in p.links:
        if l.startswith(("mailto:", "http", "#", "tel:")) and not l.startswith("https://kookyecat.es"): continue
        if l.startswith("/api/"): continue
        if not os.path.exists(url_to_path(l)): errs.append(f"{rel}: enlace roto {l}")
for t, r in titles.items():
    if len(r) > 1: warns.append(f"title duplicado «{t}»: {r}")
for d, r in descs.items():
    if len(r) > 1: warns.append(f"description duplicada: {r}")
for x in ("sitemap.xml", "news-sitemap.xml", "feed.xml", "robots.txt", "site.webmanifest", "404.html", "favicon.ico"):
    pth = os.path.join(out, x)
    if not os.path.exists(pth): errs.append(f"falta {x}"); continue
    if x.endswith(".xml"):
        try: xml.dom.minidom.parse(pth)
        except Exception as ex: errs.append(f"{x}: XML inválido ({ex})")
    if x.endswith(".webmanifest"):
        try: json.load(open(pth))
        except Exception as ex: errs.append(f"{x}: JSON inválido")
sm = open(os.path.join(out, "sitemap.xml"), encoding="utf-8").read() if os.path.exists(os.path.join(out, "sitemap.xml")) else ""
for loc in re.findall(r"<loc>([^<]+)</loc>", sm):
    if loc.startswith("http") and "/media/" not in loc and not os.path.exists(url_to_path(loc)): errs.append(f"sitemap: {loc} no existe")
print(f"{len(pages)} páginas revisadas")
for w in warns: print("AVISO", w)
for x in errs: print("ERROR", x)
print("OK" if not errs else f"{len(errs)} errores")
sys.exit(1 if errs else 0)
