"""Comentarios con Remark42 (alojado en tu VPS, en comentarios.<dominio>). Solo se muestran si están activados:
`python3 run.py comments on` (crea data/comments.on) o "comments": {"enabled": true} en config.json."""
import os

def conf(cfg):
    c = dict(cfg.get("comments") or {})
    flag = os.path.join(os.path.dirname(cfg.get("db_path") or "data/gamenews.db") or ".", "comments.on")
    if not (c.get("enabled") or os.path.exists(flag)):
        return None
    dom = cfg["base_url"].replace("https://", "").replace("http://", "").rstrip("/")
    if dom.startswith("www."):
        dom = dom[4:]
    return {"host": (c.get("host") or f"https://comentarios.{dom}").rstrip("/"),
            "site_id": c.get("site_id") or "kookyecat", "domain": dom}

def flag_path(cfg):
    return os.path.join(os.path.dirname(cfg.get("db_path") or "data/gamenews.db") or ".", "comments.on")
