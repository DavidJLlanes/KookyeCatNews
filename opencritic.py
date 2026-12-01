"""Notas de la crítica de OpenCritic (vía RapidAPI) para las fichas y la página «Mejor valorados». Sin IA.
Clave en /etc/gamenews.env → OPENCRITIC_RAPIDAPI_KEY (opcional: OPENCRITIC_RAPIDAPI_HOST, OPENCRITIC_MAX_CALLS_DAY).
Como la cuota gratuita es pequeña, hay un tope diario de llamadas y todo se guarda en data/opencritic.json (si algo falla, se conserva lo anterior)."""
import json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import date

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
LISTS = {"popular": "/game/popular", "recent": "/game/recently-released"}
LIST_TTL = 12 * 3600
GAME_TTL = 30 * 24 * 3600

def _path(cfg):
    return os.path.join(os.path.dirname(cfg["db_path"]) or ".", "opencritic.json")

def key():
    return os.environ.get("OPENCRITIC_RAPIDAPI_KEY", "").strip()

def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def load(cfg):
    try:
        return json.load(open(_path(cfg), encoding="utf-8"))
    except Exception:
        return {}

def _save(cfg, d):
    p = _path(cfg); tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, p)

class Budget(Exception):
    pass

def _call(d, path):
    """Una llamada a la API respetando el tope diario; 401/403/429 cierran el día."""
    host = os.environ.get("OPENCRITIC_RAPIDAPI_HOST", "opencritic-api.p.rapidapi.com").strip()
    cap = int(os.environ.get("OPENCRITIC_MAX_CALLS_DAY", "20") or 20)
    today = date.today().isoformat(); c = d.setdefault("calls", {})
    if c.get("day") != today:
        c.clear(); c.update({"day": today, "n": 0})
    if c.get("blocked") or c["n"] >= cap:
        raise Budget("tope diario")
    c["n"] += 1
    req = urllib.request.Request(f"https://{host}{path}", headers={"X-RapidAPI-Key": key(), "X-RapidAPI-Host": host, "User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        if ex.code in (401, 403, 429):
            c["blocked"] = True
        raise

def entry(x):
    """Normaliza un juego de OpenCritic; None si aún no tiene nota (OpenCritic usa -1)."""
    try:
        score = round(float(x.get("topCriticScore")))
    except (TypeError, ValueError):
        return None
    if score <= 0 or not x.get("id") or not x.get("name"):
        return None
    rec = x.get("percentRecommended")
    return {"id": int(x["id"]), "name": str(x["name"]).strip(), "score": score, "tier": str(x.get("tier") or ""),
            "rec": (round(float(rec)) if isinstance(rec, (int, float)) and rec >= 0 else None),
            "n": (int(x["numReviews"]) if isinstance(x.get("numReviews"), (int, float)) and x["numReviews"] > 0 else None)}

def refresh(cfg, names=(), max_new=3):
    if not key():
        print("[opencritic] sin OPENCRITIC_RAPIDAPI_KEY en el entorno: no se consulta")
        return
    d = load(cfg); changed = False
    try:
        for k, path in LISTS.items():          # cada lista es independiente: si una falla (timeout, etc.) se guardan las demás
            cur = d.get(k) or {}
            if time.time() - cur.get("t", 0) < LIST_TTL:
                continue
            try:
                items = [e for e in (entry(x) for x in (_call(d, path) or [])) if e]
            except (Budget, urllib.error.HTTPError):
                raise
            except Exception as ex:
                print(f"[opencritic] {path}: {ex}"); continue
            if items:
                d[k] = {"t": int(time.time()), "v": items}; changed = True
        games = d.setdefault("games", {}); known = {e["name"] for k in LISTS for e in (d.get(k) or {}).get("v", [])}
        new = 0
        for name in names:
            n = _norm(name)
            if not n or new >= max_new or any(_norm(x) == n for x in known) or time.time() - (games.get(n) or {}).get("t", 0) < GAME_TTL:
                continue
            new += 1
            hits = _call(d, "/game/search?criteria=" + urllib.parse.quote(name)) or []
            hit = next((h for h in hits if _norm(h.get("name")) == n), None)
            e = entry(_call(d, f"/game/{int(hit['id'])}")) if hit else None
            games[n] = dict(e or {"miss": True}, t=int(time.time())); changed = True
    except Budget:
        pass
    except urllib.error.HTTPError as ex:
        print(f"[opencritic] la API respondió HTTP {ex.code}: {ex.read()[:200]!r}")
    except Exception as ex:
        print("[opencritic] sin datos nuevos:", ex)
    _save(cfg, d)      # también guarda el contador de llamadas
    if changed:
        print("[opencritic] actualizado")

def index(cfg):
    """nombre normalizado → entrada con nota (listas + juegos buscados)."""
    d = load(cfg); out = {}
    for k in LISTS:
        for e in (d.get(k) or {}).get("v", []):
            out[_norm(e["name"])] = e
    for n, e in (d.get("games") or {}).items():
        if not e.get("miss") and e.get("score"):
            out.setdefault(n, e)
    return out

def best(cfg, limit=25, only=None):
    d = load(cfg); seen, out = set(), []
    for k in ([only] if only else LISTS):
        for e in (d.get(k) or {}).get("v", []):
            if e["id"] not in seen:
                seen.add(e["id"]); out.append(e)
    out.sort(key=lambda e: (-e["score"], e["name"]))
    return out[:limit], max([(d.get(k) or {}).get("t", 0) for k in ([only] if only else LISTS)] or [0])


if __name__ == "__main__":       # diagnóstico: venv/bin/python opencritic.py test   (con la clave en el entorno)
    import sys
    if sys.argv[1:] == ["test"]:
        host = os.environ.get("OPENCRITIC_RAPIDAPI_HOST", "opencritic-api.p.rapidapi.com").strip()
        print("clave:", "sí (%d caracteres)" % len(key()) if key() else "NO: falta OPENCRITIC_RAPIDAPI_KEY", "| host:", host)
        for path in ("/game/popular", "/game/recently-released"):
            try:
                req = urllib.request.Request(f"https://{host}{path}", headers={"X-RapidAPI-Key": key(), "X-RapidAPI-Host": host, "User-Agent": UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = json.loads(r.read().decode())
                good = [e for e in (entry(x) for x in body) if e] if isinstance(body, list) else []
                print(path, "→ HTTP 200,", len(body) if isinstance(body, list) else type(body).__name__, "juegos,", len(good), "con nota")
                if body and not good: print("  primer elemento:", json.dumps(body[0])[:300])
            except urllib.error.HTTPError as ex:
                print(path, "→ HTTP", ex.code, ex.read()[:300])
            except Exception as ex:
                print(path, "→ error:", ex)
