"""Imágenes de las noticias: se toman de los propios feeds (media:content, enclosure, <img>), se descargan una vez,
se reescalan a WebP y se sirven desde nuestro dominio. Cada imagen lleva crédito y enlace a la fuente de origen."""
import hashlib, io, os, re, sys, urllib.request

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)
BAD = re.compile(r"(avatar|logo|icon|sprite|pixel|tracking|gravatar|emoji|1x1|badge|\.svg|\.gif)(\b|[._-])", re.I)

def entry_image(e):
    """Mejor URL de imagen candidata de una entrada de feedparser (o None)."""
    cands = []
    for m in e.get("media_content") or []:
        if m.get("url") and (m.get("medium") == "image" or "image" in (m.get("type") or "") or not m.get("type")):
            cands.append((int(m.get("width") or 0), m["url"]))
    for m in e.get("media_thumbnail") or []:
        if m.get("url"):
            cands.append((int(m.get("width") or 0), m["url"]))
    for m in (e.get("enclosures") or []) + [l for l in e.get("links", []) if l.get("rel") == "enclosure"]:
        if "image" in (m.get("type") or "") and (m.get("href") or m.get("url")):
            cands.append((0, m.get("href") or m.get("url")))
    html = (e.get("summary") or "") + " ".join(c.get("value", "") for c in e.get("content") or [])
    for u in IMG_RE.findall(html):
        cands.append((0, u))
    cands = [(w, u) for w, u in cands if u.startswith("http") and not BAD.search(u.split("?")[0])]
    if not cands:
        return None
    cands.sort(key=lambda x: -x[0])
    return cands[0][1]

def poor(im):
    """True si la imagen es plana, casi negra o casi blanca (logos, banners vacíos, capturas inservibles)."""
    from PIL import ImageStat
    st = ImageStat.Stat(im.convert("L").resize((64, 64)))
    return st.stddev[0] < 16 or st.mean[0] < 18 or st.mean[0] > 242

def avg_hex(im):
    r, g, b = im.convert("RGB").resize((1, 1), 1).getpixel((0, 0))
    return "%02x%02x%02x" % (r // 2, g // 2, b // 2)     # oscurecido al 50 %: marcador mientras carga

def fetch(url, outdir, min_w=600, min_h=300, max_bytes=8_000_000):
    """Descarga, valida y guarda como WebP (≤1200 px de ancho). Devuelve dict o None."""
    from PIL import Image   # si falta Pillow, lo gestiona pick() sin romper el resto del flujo
    os.makedirs(outdir, exist_ok=True)
    h = hashlib.sha1(url.encode()).hexdigest()[:16]
    path = os.path.join(outdir, h + ".webp")
    meta = path + ".txt"
    if os.path.exists(meta):                       # ya procesada (o descartada)
        v = open(meta).read().split()
        return {"file": h + ".webp", "w": int(v[0]), "h": int(v[1]), "ahash": v[2], "c": (v[3] if len(v) > 3 else None)} if v[0] != "0" else None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/*"})
        with urllib.request.urlopen(req, timeout=20) as r:
            if "image" not in (r.headers.get("Content-Type") or ""):
                raise ValueError("no es imagen")
            data = r.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("demasiado grande")
        im = Image.open(io.BytesIO(data)); im.load()
        if im.width < min_w or im.height < min_h or im.width / im.height > 3 or im.height / im.width > 1.6:
            raise ValueError("tamaño/proporción no válidos")
        im = im.convert("RGB")
        if poor(im):
            raise ValueError("imagen plana, oscura o sin contenido")
        if im.width > 1200:
            im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        im.save(path, "WEBP", quality=80, method=6)
        g = im.convert("L").resize((8, 8)); px = list(g.getdata()); avg = sum(px) / 64
        ah = "".join("1" if p > avg else "0" for p in px)
        col = avg_hex(im)
        open(meta, "w").write(f"{im.width} {im.height} {ah} {col}")
        return {"file": h + ".webp", "w": im.width, "h": im.height, "ahash": ah, "c": col}
    except Exception:
        open(meta, "w").write("0 0 0")
        return None

def similar(a, b):
    return sum(x != y for x, y in zip(a, b)) <= 6

def official_sources(feeds_path=None):
    """Nombres de las fuentes marcadas como oficiales en feeds.json (sus imágenes son material de prensa propio)."""
    import json
    try:
        f = json.load(open(feeds_path or os.environ.get("GAMENEWS_FEEDS", "feeds.json"), encoding="utf-8"))
        return {x["name"] for x in (f["feeds"] if isinstance(f, dict) else f) if x.get("official")}
    except Exception:
        return set()

def pick(arts, outdir, want=3, official_only=True):
    """Hasta `want` imágenes distintas de los artículos del cluster. Con official_only (por defecto) solo se usan
    las de fuentes oficiales (editoras y plataformas); las de otros medios no se copian nunca."""
    got = []
    for a in sorted(arts, key=lambda a: -a.get("official", 0)):
        u = a.get("image")
        if not u or (official_only and not a.get("official")):
            continue
        try:
            r = fetch(u, outdir)
        except ImportError:
            print("[images] falta Pillow: venv/bin/pip install -r requirements.txt", file=sys.stderr)
            return got
        if not r or any(similar(r["ahash"], g["ahash"]) for g in got):
            continue
        got.append({"file": r["file"], "w": r["w"], "h": r["h"], "ahash": r["ahash"], "c": r.get("c"),
                    "credit": a["source"], "url": a["url"]})
        if len(got) >= want:
            break
    return got
