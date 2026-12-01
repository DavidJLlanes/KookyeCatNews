"""Mínimos históricos de precio (IsThereAnyDeal) para la página «Mínimos históricos». Sin IA.
Clave gratuita en /etc/gamenews.env → ITAD_API_KEY (se crea en https://isthereanydeal.com/apps/). Se guarda en data/deals.json;
si la API falla se conserva lo anterior. Diagnóstico: `venv/bin/python itad.py test` (con la clave en el entorno)."""
import json, os, time, urllib.error, urllib.parse, urllib.request

UA = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
API = "https://api.isthereanydeal.com/deals/v2"
TTL = 6 * 3600

def key():
    return os.environ.get("ITAD_API_KEY", "").strip()

def _path(cfg):
    return os.path.join(os.path.dirname(cfg["db_path"]) or ".", "deals.json")

def load(cfg):
    try:
        return json.load(open(_path(cfg), encoding="utf-8"))
    except Exception:
        return {}

def _amount(x):
    """Importe de un precio de ITAD ({'amount': 4.99, ...}) o de un número suelto."""
    if isinstance(x, dict):
        x = x.get("amount")
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def parse(d):
    """list[] de /deals/v2 → ofertas que están en su mínimo histórico (precio ≤ mínimo histórico), de mayor a menor descuento."""
    out = []
    for it in (d or {}).get("list", []) or []:
        dl = it.get("deal") or {}
        price, reg, low = _amount(dl.get("price")), _amount(dl.get("regular")), _amount(dl.get("historyLow"))
        title = (it.get("title") or "").strip()
        if not title or price is None or not reg or reg <= 0 or low is None:
            continue
        if it.get("type") != "game" or price > low + 0.011:
            continue
        cut = int(dl.get("cut") or round(100 * (1 - price / reg)))
        if cut < 20:
            continue
        out.append({"title": title, "slug": it.get("slug") or "", "price": round(price, 2), "regular": round(reg, 2), "cut": cut,
                    "shop": ((dl.get("shop") or {}).get("name") or "").strip(), "exp": dl.get("expiry") or ""})
    out.sort(key=lambda x: (-x["cut"], x["title"]))
    return out

def _page(offset):
    """Una página de ofertas, de mayor a menor descuento (si la API rechazara ese orden, se pide sin él)."""
    p = {"key": key(), "country": "ES", "limit": 200, "offset": offset}
    try:
        return _get(dict(p, sort="-cut"))
    except urllib.error.HTTPError as ex:
        print(f"[itad] sort=-cut rechazado (HTTP {ex.code}); se usa el orden por defecto")
        return _get(p)

def _get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def refresh(cfg):
    if not key():
        return
    cur = load(cfg)
    if time.time() - cur.get("t", 0) < TTL:
        return
    try:
        items, offset = [], 0
        for _ in range(5):                                   # hasta 1000 ofertas (5 llamadas)
            d = _page(offset)
            items += parse(d)
            if not d.get("hasMore"):
                break
            offset = d.get("nextOffset") or offset + 200
            time.sleep(1)
        if items:
            tmp = _path(cfg) + ".tmp"
            json.dump({"t": int(time.time()), "v": items[:60]}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, _path(cfg))
            print(f"[itad] actualizado: {len(items)} mínimos históricos")
        else:
            print("[itad] la API respondió pero ninguna oferta está en su mínimo histórico (¿cambió el formato? prueba: python itad.py test)")
    except Exception as ex:
        print("[itad] sin datos nuevos:", ex)

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["test"]:
        if not key():
            sys.exit("Falta ITAD_API_KEY en el entorno")
        d = _page(0)
        li = d.get("list") or []
        print("tipos:", sorted({str(x.get("type")) for x in li}), "| descuentos del primero y último:", (li[0].get("deal") or {}).get("cut") if li else None, (li[-1].get("deal") or {}).get("cut") if li else None)
        print("ofertas recibidas:", len(li), "| hasMore:", d.get("hasMore"))
        if li:
            print("primer elemento:", json.dumps(li[0], ensure_ascii=False)[:700])
        print("en mínimo histórico:", len(parse(d)))
