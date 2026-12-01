"""IGDB (Twitch) para el calendario de lanzamientos y las fichas de juego. Credenciales en el entorno:
IGDB_CLIENT_ID e IGDB_CLIENT_SECRET (/etc/gamenews.env). Sin ellas no hace nada. Solo datos factuales (fecha, plataformas, géneros, estudio);
no se usan portadas ni resúmenes de IGDB. Datos de IGDB.com (atribución obligatoria en las páginas)."""
import json, os, re, time, urllib.parse, urllib.request

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"

def _dir(cfg):
    return os.path.dirname(cfg["db_path"]) or "."

def creds():
    i, s = os.environ.get("IGDB_CLIENT_ID", "").strip(), os.environ.get("IGDB_CLIENT_SECRET", "").strip()
    return (i, s) if i and s else None

def _token(cfg, cid, sec):
    p = os.path.join(_dir(cfg), "igdb.token")
    try:
        t = json.load(open(p))
        if t["exp"] > time.time() + 3600 and t.get("cid") == cid:
            return t["tok"]
    except Exception:
        pass
    url = "https://id.twitch.tv/oauth2/token?" + urllib.parse.urlencode({"client_id": cid, "client_secret": sec, "grant_type": "client_credentials"})
    with urllib.request.urlopen(urllib.request.Request(url, method="POST", headers={"User-Agent": UA}), timeout=20) as r:
        d = json.loads(r.read().decode())
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"tok": d["access_token"], "exp": time.time() + int(d.get("expires_in", 3600000)), "cid": cid}, f)
    return d["access_token"]

def _q(endpoint, body, cid, tok):
    req = urllib.request.Request("https://api.igdb.com/v4/" + endpoint, data=body.encode("utf-8"), method="POST",
                                 headers={"Client-ID": cid, "Authorization": "Bearer " + tok, "Accept": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

def _game(g):
    comps = g.get("involved_companies") or []
    dev = [c["company"]["name"] for c in comps if c.get("developer") and c.get("company")]
    pub = [c["company"]["name"] for c in comps if c.get("publisher") and c.get("company")]
    return {"name": g.get("name", ""), "slug": g.get("slug", ""), "ts": g.get("first_release_date"),
            "plats": [p.get("abbreviation") or p.get("name") for p in (g.get("platforms") or []) if p.get("abbreviation") or p.get("name")],
            "genres": [x["name"] for x in (g.get("genres") or []) if x.get("name")], "dev": dev[:2], "pub": pub[:2]}

FIELDS = "name,slug,first_release_date,platforms.abbreviation,platforms.name,genres.name,involved_companies.developer,involved_companies.publisher,involved_companies.company.name"

def refresh(cfg, force=False, hours=12, days=75):
    """Calendario: juegos con fecha en los próximos `days` días y algo de expectación (hypes)."""
    c = creds()
    if not c:
        return
    path = os.path.join(_dir(cfg), "igdb.json")
    if not force and os.path.exists(path) and time.time() - os.path.getmtime(path) < hours * 3600:
        return
    try:
        tok = _token(cfg, *c)
        now = int(time.time())
        body = (f"fields {FIELDS},hypes; where first_release_date >= {now} & first_release_date < {now + days * 86400} & hypes >= 3 & version_parent = null; "
                "sort first_release_date asc; limit 200;")
        games = [_game(g) for g in _q("games", body, c[0], tok)]
        games = [g for g in games if g["name"] and g["ts"]]
        if games:
            json.dump({"t": now, "cal": games}, open(path, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"[igdb] calendario: {len(games)} juegos")
    except Exception as ex:
        print("[igdb] sin datos nuevos:", ex)

def _norm(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())

def lookup(cfg, names, max_new=8, stale_days=30):
    """Ficha de cada juego citado en las noticias (coincidencia exacta del nombre); caché en data/igdb_games.json."""
    c = creds()
    if not c:
        return
    path = os.path.join(_dir(cfg), "igdb_games.json")
    try:
        cache = json.load(open(path, encoding="utf-8"))
    except Exception:
        cache = {}
    todo = [n for n in dict.fromkeys(names) if n and (_norm(n) not in cache or time.time() - cache[_norm(n)].get("t", 0) > stale_days * 86400)][:max_new]
    if not todo:
        return
    try:
        tok = _token(cfg, *c)
        for n in todo:
            time.sleep(0.4)
            q = n.replace("\\\\", " ").replace('"', " ")
            res = _q("games", f'search "{q}"; fields {FIELDS}; limit 5;', c[0], tok)
            hit = next((g for g in res if _norm(g.get("name", "")) == _norm(n)), None)
            cache[_norm(n)] = dict(_game(hit), t=int(time.time())) if hit else {"miss": True, "t": int(time.time())}
        json.dump(cache, open(path, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"[igdb] fichas consultadas: {len(todo)}")
    except Exception as ex:
        print("[igdb] fichas sin datos nuevos:", ex)

def load(cfg):
    d = {"cal": [], "games": {}}
    try:
        d["cal"] = json.load(open(os.path.join(_dir(cfg), "igdb.json"), encoding="utf-8")).get("cal", [])
    except Exception:
        pass
    try:
        d["games"] = json.load(open(os.path.join(_dir(cfg), "igdb_games.json"), encoding="utf-8"))
    except Exception:
        pass
    return d
