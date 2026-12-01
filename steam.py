"""Datos públicos de Steam (sin IA, sin clave de API) para las secciones automáticas: ofertas, más vendidos y próximos lanzamientos.
Se guardan en data/steam.json y se refrescan como mucho cada 3 horas. Si Steam no responde se conserva el último dato bueno."""
import json, os, time, urllib.request

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
URL = "https://store.steampowered.com/api/featuredcategories?cc=es&l=spanish"
APP = "https://store.steampowered.com/api/appdetails?appids={}&cc=es&l=spanish&filters=basic,release_date"

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def _item(x):
    return {"id": x.get("id"), "name": (x.get("name") or "").strip(), "pct": int(x.get("discount_percent") or 0),
            "orig": x.get("original_price"), "final": x.get("final_price"), "cur": x.get("currency") or "EUR",
            "until": x.get("discount_expiration")}

def refresh(cfg, force=False, hours=3):
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "steam.json")
    if not force and os.path.exists(path) and time.time() - os.path.getmtime(path) < hours * 3600:
        return
    try:
        d = _get(URL)
        out = {"t": int(time.time())}
        for key, src in (("ofertas", "specials"), ("vendidos", "top_sellers"), ("proximos", "coming_soon")):
            items = [_item(x) for x in (d.get(src) or {}).get("items", []) if x.get("id") and x.get("name")]
            out[key] = items[:20]
        for it in out.get("proximos", [])[:12]:          # fecha de lanzamiento: una consulta por juego, con pausa
            try:
                time.sleep(1.2)
                a = _get(APP.format(it["id"]))[str(it["id"])]
                if a.get("success"):
                    rd = (a["data"].get("release_date") or {})
                    it["date"] = rd.get("date") or ""
            except Exception:
                pass
        if any(out.get(k) for k in ("ofertas", "vendidos", "proximos")):
            json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"[steam] ofertas {len(out['ofertas'])}, vendidos {len(out['vendidos'])}, próximos {len(out['proximos'])}")
    except Exception as ex:
        print("[steam] sin datos nuevos:", ex)

def load(cfg):
    try:
        return json.load(open(os.path.join(os.path.dirname(cfg["db_path"]) or ".", "steam.json"), encoding="utf-8"))
    except Exception:
        return None
