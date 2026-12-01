"""Texto completo de las fuentes, SOLO como material de trabajo del redactor (nunca se publica ni se copia).
Respeta robots.txt, identifica al bot y guarda el resultado en articles.full ('-' = no se pudo, para no reintentar).
Si algo falla, el flujo sigue con el resumen del RSS como hasta ahora."""
import os, re, urllib.error, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from urllib.parse import urlparse

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
SKIP = {"script", "style", "noscript", "nav", "footer", "aside", "header", "form", "svg", "iframe", "button", "select", "template"}
JUNK = re.compile(r"suscr[ií]be|cookies|newsletter|todos los derechos|all rights reserved|copyright|política de privacidad|"
                  r"privacy policy|síguenos|follow us|lee también|read more|advertisement|publicidad", re.I)
_robots = {}

class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0; self.art = 0; self.in_p = False; self.buf = []
        self.all, self.inart = [], []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag == "article":
            self.art += 1
        elif tag == "p" and not self.skip:
            self.in_p = True; self.buf = []

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "article":
            self.art = max(0, self.art - 1)
        elif tag == "p" and self.in_p:
            self.in_p = False
            t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if len(t) >= 50 and not JUNK.search(t):
                self.all.append(t)
                if self.art:
                    self.inart.append(t)

    def handle_data(self, data):
        if self.in_p and not self.skip:
            self.buf.append(data)

def extract(html, max_chars=5000):
    """Párrafos del cuerpo principal (dentro de <article> si lo hay), sin repetidos, cortados en límite de párrafo."""
    p = _P()
    try:
        p.feed(html)
    except Exception:
        pass
    paras = p.inart if sum(len(x) for x in p.inart) >= 400 else p.all
    out, seen, n = [], set(), 0
    for t in paras:
        if t in seen:
            continue
        seen.add(t)
        if n + len(t) > max_chars:
            break
        out.append(t); n += len(t) + 1
    return "\n".join(out)

def allowed(url):
    """robots.txt del dominio (en caché durante la ejecución). Sin robots.txt (404) se permite; si no se puede leer, no."""
    u = urlparse(url)
    base = f"{u.scheme}://{u.netloc}"
    rp = _robots.get(base)
    if rp is None:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=8) as r:
                rp.parse(r.read(300000).decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as ex:
            rp.parse([] if ex.code == 404 else ["User-agent: *", "Disallow: /"])
        except Exception:
            rp.parse(["User-agent: *", "Disallow: /"])
        _robots[base] = rp
    return rp.can_fetch(UA, url)

def fetch(url, max_chars=5000, timeout=8):
    """Texto del cuerpo o '' si no se puede (robots, error, no es HTML, sin texto útil)."""
    if not url.startswith(("http://", "https://")) or not allowed(url):
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "es,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = r.headers.get("Content-Type") or ""
            if "html" not in ctype.lower():
                return ""
            raw = r.read(1500000)
        m = re.search(r"charset=([\w-]+)", ctype)
        try:
            html = raw.decode(m.group(1) if m else "utf-8", "replace")
        except LookupError:
            html = raw.decode("utf-8", "replace")
        txt = extract(html, max_chars)
        return txt if len(txt) >= 300 else ""
    except Exception:
        return ""

def enrich(cfg, con, arts):
    """Añade a['full'] (texto) a hasta `fulltext_per_story` fuentes de dominios distintos: primero oficiales, luego las más recientes.
    Lo ya descargado se reutiliza desde la base de datos. No hace nada en modo prueba ni con "fulltext": false."""
    if not cfg.get("fulltext", True) or os.environ.get("GAMENEWS_MOCK") == "1":
        return arts
    maxc = int(cfg.get("fulltext_max_chars", 5000))
    left = int(cfg.get("fulltext_per_story", 3))
    seen = set()
    for a in sorted(arts, key=lambda x: (-int(x.get("official") or 0), -(x.get("published") or 0))):
        if left <= 0 or a["domain"] in seen:
            continue
        if a.get("full") not in (None, ""):
            if a["full"] != "-":
                seen.add(a["domain"]); left -= 1
            continue
        txt = fetch(a["url"], maxc)
        con.execute("UPDATE articles SET full=? WHERE id=?", (txt or "-", a["id"]))
        a["full"] = txt or "-"
        if txt:
            seen.add(a["domain"]); left -= 1
    con.commit()
    return arts

def text_of(a):
    """Titular + resumen + texto completo (si lo hay) de una fuente."""
    full = a.get("full")
    return a["title"] + " " + a["summary"] + (" " + full if full and full != "-" else "")
