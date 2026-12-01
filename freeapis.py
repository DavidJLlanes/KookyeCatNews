"""Datos de APIs gratuitas (sin IA) para las secciones «Juegos gratis», «Free to play», «Twitch» y «Jugadores en Steam».
Todo se guarda en data/free.json. Cada fuente se refresca por separado y, si falla, se conserva su último dato bueno."""
import json, os, re, time, urllib.parse, urllib.request

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
TTL = {"epic": 3 * 3600, "gamerpower": 3 * 3600, "ftg": 24 * 3600, "twitch": 25 * 60, "players": 3600}
EPIC = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=es-ES&country=ES&allowCountries=ES"
GP = "https://www.gamerpower.com/api/giveaways?type=game&sort-by=popularity"
FTG = "https://www.freetogame.com/api/games?sort-by=popularity"
PLAYERS = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={}"

def _path(cfg):
    return os.path.join(os.path.dirname(cfg["db_path"]) or ".", "free.json")

def load(cfg):
    try:
        return json.load(open(_path(cfg), encoding="utf-8"))
    except Exception:
        return {}

def _get(url, headers=None):
    h = {"User-Agent": UA, "Accept": "application/json"}; h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

# ---- Epic Games Store: juegos gratis de la semana y próximos
def parse_epic(d):
    now, nxt = [], []
    els = (((d or {}).get("data") or {}).get("Catalog") or {}).get("searchStore", {}).get("elements", []) or []
    for x in els:
        title = (x.get("title") or "").strip()
        if not title:
            continue
        slug = ""
        for m in (x.get("offerMappings") or []) + ((x.get("catalogNs") or {}).get("mappings") or []):
            if m.get("pageSlug"):
                slug = m["pageSlug"]; break
        slug = slug or (x.get("productSlug") or x.get("urlSlug") or "")
        slug = re.sub(r"/home$", "", slug)
        url = f"https://store.epicgames.com/es-ES/p/{slug}" if slug and "mystery" not in slug else "https://store.epicgames.com/es-ES/free-games"
        price = (((x.get("price") or {}).get("totalPrice") or {}).get("fmtPrice") or {}).get("originalPrice") or ""
        promos = x.get("promotions") or {}
        def span(key, free_only):
            for blk in promos.get(key) or []:
                for o in blk.get("promotionalOffers") or []:
                    if not free_only or (o.get("discountSetting") or {}).get("discountPercentage") == 0:
                        return o.get("startDate"), o.get("endDate")
            return None
        cur, up = span("promotionalOffers", True), span("upcomingPromotionalOffers", True)
        it = {"name": title, "url": url, "price": price}
        if cur:
            it["start"], it["end"] = cur; now.append(it)
        elif up:
            it["start"], it["end"] = up; nxt.append(it)
    return {"now": now, "next": nxt}

def parse_gp(d):
    out = []
    for g in d if isinstance(d, list) else []:
        if g.get("status") not in (None, "Active"):
            continue
        t = re.sub(r"\s+(Giveaway|Free Game)$", "", (g.get("title") or "").strip(), flags=re.I)
        t = re.sub(r"\s*\((steam|epic games|gog|ubisoft|itch\.io|xbox|ps\d|drm-free)[^)]*\)\s*$", "", t, flags=re.I).strip()
        out.append({"name": t or g.get("title", ""), "worth": g.get("worth") if g.get("worth") not in (None, "N/A") else "",
                    "platforms": g.get("platforms") or "", "end": g.get("end_date") if g.get("end_date") not in (None, "N/A") else "",
                    "url": g.get("gamerpower_url") or "https://www.gamerpower.com/", "users": g.get("users") or 0})
    return out[:24]

def parse_ftg(d):
    return [{"name": g.get("title", ""), "genre": g.get("genre", ""), "platform": g.get("platform", ""), "dev": g.get("developer", ""),
             "date": g.get("release_date", ""), "url": g.get("freetogame_profile_url") or "https://www.freetogame.com/"}
            for g in (d if isinstance(d, list) else [])[:30] if g.get("title")]

# ---- Twitch Helix
def twitch(cfg):
    import igdb
    c = igdb.creds()
    if not c:
        return None
    hd = {"Client-Id": c[0], "Authorization": "Bearer " + igdb._token(cfg, *c)}
    allv = _get("https://api.twitch.tv/helix/streams?first=100", hd).get("data", [])
    es = _get("https://api.twitch.tv/helix/streams?first=30&language=es", hd).get("data", [])
    games = {}
    for s in allv:
        k = s.get("game_id")
        if k and s.get("game_name"):
            g = games.setdefault(k, {"name": s["game_name"], "viewers": 0, "streams": 0}); g["viewers"] += s.get("viewer_count", 0); g["streams"] += 1
    top = sorted(games.values(), key=lambda g: -g["viewers"])[:15]
    st = [{"name": s.get("user_name", ""), "login": s.get("user_login", ""), "game": s.get("game_name", ""), "viewers": s.get("viewer_count", 0)} for s in es[:15]]
    return {"games": top, "es": st}

# ---- Steam: jugadores ahora mismo en los juegos destacados que ya conocemos
def players(cfg):
    import steam
    sd = steam.load(cfg) or {}
    seen, items = set(), []
    for k in ("vendidos", "ofertas"):
        for x in sd.get(k, []):
            if x["id"] not in seen:
                seen.add(x["id"]); items.append(x)
    out = []
    for x in items[:36]:
        try:
            time.sleep(0.3)
            n = (_get(PLAYERS.format(x["id"])).get("response") or {}).get("player_count")
            if n:
                out.append({"id": x["id"], "name": x["name"], "players": int(n)})
        except Exception:
            pass
    return sorted(out, key=lambda x: -x["players"])

def refresh(cfg, force=False):
    p = _path(cfg); data = load(cfg); changed = []
    jobs = (("epic", lambda: parse_epic(_get(EPIC))), ("gamerpower", lambda: parse_gp(_get(GP))), ("ftg", lambda: parse_ftg(_get(FTG))),
            ("twitch", lambda: twitch(cfg)), ("players", lambda: players(cfg)))
    for key, fn in jobs:
        cur = data.get(key) or {}
        if not force and time.time() - cur.get("t", 0) < TTL[key]:
            continue
        try:
            v = fn()
            if v:
                data[key] = {"t": int(time.time()), "v": v}; changed.append(key)
        except Exception as ex:
            print(f"[free] {key}: sin datos nuevos ({ex})")
    if changed:
        tmp = p + ".tmp"
        json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, p)
        print("[free] actualizado:", ", ".join(changed))
