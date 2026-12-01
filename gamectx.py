"""Contexto propio y verificable para el redactor: datos que la web ya tiene (IGDB, OpenCritic, ofertas de ITAD, noticias anteriores)
sobre los juegos de la noticia. Solo datos factuales ya almacenados; nada se consulta en Internet desde aquí."""
import json, os, re, time, unicodedata
from datetime import datetime

def _n(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)

def _load(cfg, name):
    p = os.path.join(os.path.dirname(cfg["db_path"]) or ".", name)
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}

def _eur(x):
    return f"{x:.2f}".replace(".", ",") + " €"

def lines(cfg, con, games, exclude_cluster=None):
    """Lista de frases de contexto (texto plano) para los juegos dados. Vacía si no hay nada fiable."""
    out = []
    if not games:
        return out
    ig = _load(cfg, "igdb_games.json")
    oc = {}
    try:
        import opencritic
        oc = {_n(k): v for k, v in opencritic.index(cfg).items()}
    except Exception:
        pass
    dl = _load(cfg, "deals.json")
    deals = dl.get("v") or [] if time.time() - dl.get("t", 0) < 12 * 3600 else []
    for g in games[:3]:
        k = _n(g)
        x = ig.get(k)
        if x and not x.get("miss"):
            bits = []
            if x.get("dev"):
                bits.append("desarrollado por " + ", ".join(x["dev"]))
            if x.get("pub") and x.get("pub") != x.get("dev"):
                bits.append("distribuido por " + ", ".join(x["pub"]))
            if x.get("ts"):
                bits.append("fecha de lanzamiento en la base de datos: " + datetime.fromtimestamp(x["ts"]).strftime("%d/%m/%Y"))
            if x.get("plats"):
                bits.append("plataformas: " + ", ".join(x["plats"][:8]))
            if x.get("genres"):
                bits.append("géneros: " + ", ".join(x["genres"][:3]))
            if bits:
                out.append(f"{g} ({'; '.join(bits)}) [IGDB]")
        e = oc.get(k)
        if e and e.get("score"):
            extra = f", recomendado por el {e['rec']} % de la crítica" if e.get("rec") else ""
            out.append(f"{g}: nota de la crítica en OpenCritic {e['score']}/100{extra} [OpenCritic]")
        for d in deals:
            if _n(d["title"]) == k:
                out.append(f"{g}: {_eur(d['price'])} en {d['shop'] or 'tienda'} (precio habitual {_eur(d['regular'])}, -{d['cut']} %), "
                           f"su mínimo histórico según IsThereAnyDeal [IsThereAnyDeal]")
                break
        try:
            rows = con.execute("SELECT title,published_at FROM stories WHERE status='published' AND games LIKE ? AND cluster_id IS NOT ? "
                               "ORDER BY published_at DESC LIMIT 2", ('%"' + g.replace('"', "") + '"%', exclude_cluster)).fetchall()
        except Exception:
            rows = []
        for r in rows:
            out.append(f"Noticia anterior de esta web sobre {g} ({datetime.fromtimestamp(r['published_at']).strftime('%d/%m/%Y')}): {r['title']}")
    return out
