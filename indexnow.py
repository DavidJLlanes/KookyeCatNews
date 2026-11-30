"""IndexNow: avisa automáticamente a Bing, Yandex, Seznam y Naver de las URLs nuevas. Sin datos personales.
La clave se genera una vez (data/indexnow.key) y se publica como /<clave>.txt, que es como el buscador valida el dominio."""
import json, os, secrets, urllib.request
from urllib.parse import urlparse

def key_for(cfg):
    p = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "indexnow.key")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        open(p, "w").write(secrets.token_hex(16))
    return open(p).read().strip()

def submit_new(cfg, base, urls, out_dir):
    """Escribe el fichero de clave y envía las URLs aún no enviadas. Devuelve cuántas se enviaron."""
    if not cfg.get("indexnow", True) or os.environ.get("GAMENEWS_MOCK") == "1" or not base.startswith("https://"):
        return 0
    key = key_for(cfg)
    with open(os.path.join(out_dir, f"{key}.txt"), "w") as f:
        f.write(key)
    state_p = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "indexnow_sent.json")
    try:
        sent = set(json.load(open(state_p)))
    except (OSError, ValueError):
        sent = set()
    new = [u for u in urls if u not in sent][:100]
    if not new:
        return 0
    body = json.dumps({"host": urlparse(base).netloc, "key": key, "keyLocation": f"{base}/{key}.txt", "urlList": new}).encode()
    try:
        req = urllib.request.Request(cfg.get("indexnow_endpoint", "https://api.indexnow.org/indexnow"), data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "KookyeCatNewsBot/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            ok = r.status in (200, 202)
    except Exception as ex:
        print(f"[indexnow] no enviado: {ex}")
        return 0
    if ok:
        json.dump(sorted(sent | set(new))[-5000:], open(state_p, "w"))
        print(f"[indexnow] {len(new)} URLs enviadas")
        return len(new)
    return 0
