#!/usr/bin/env python3
"""API mínima de interacción (reacciones y encuestas). Solo stdlib. Escucha en 127.0.0.1:8787 detrás de Nginx (/api/).
Sin cookies ni cuentas. Para evitar votos repetidos se guarda un hash de IP+navegador con una sal que rota cada día;
esos hashes se borran a las 48 h. Los totales se guardan en data/interact.db."""
import hashlib, json, os, re, secrets, sqlite3, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from db import load_config

KINDS = ("like", "hype", "wow", "meh", "angry")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,140}$")
LOCK = threading.Lock()
CFG = load_config(os.environ.get("GAMENEWS_CONFIG", "config.json"))
DATA = os.path.dirname(CFG["db_path"]) or "."
HOSTS = {urlparse(CFG["base_url"]).netloc, "www." + urlparse(CFG["base_url"]).netloc} | set(filter(None, os.environ.get("GAMENEWS_ALLOW_ORIGIN", "").split(",")))
_slugs = {"t": 0, "v": {}}
_hits = {}

def idb():
    con = sqlite3.connect(os.path.join(DATA, "interact.db"), timeout=10)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS counts(slug TEXT, k TEXT, n INTEGER DEFAULT 0, PRIMARY KEY(slug,k));
    CREATE TABLE IF NOT EXISTS daily(day TEXT, slug TEXT, n INTEGER DEFAULT 0, PRIMARY KEY(day,slug));
    CREATE TABLE IF NOT EXISTS seen(h TEXT, slug TEXT, k TEXT, t INTEGER, PRIMARY KEY(h,slug,k));""")
    return con

def salt():
    p = os.path.join(DATA, "api.salt")
    day = time.strftime("%Y-%m-%d", time.gmtime())
    try:
        d, s = open(p).read().split()
        if d == day:
            return s
    except (OSError, ValueError):
        pass
    s = secrets.token_hex(16)
    open(p, "w").write(f"{day} {s}")
    os.chmod(p, 0o600)
    return s

def polls():
    """slug -> nº de opciones de encuesta (None si no tiene), solo noticias publicadas. Caché de 60 s."""
    if time.time() - _slugs["t"] > 60:
        c = sqlite3.connect(CFG["db_path"]); out = {}
        try:
            for slug, poll in c.execute("SELECT slug,poll FROM stories WHERE status='published'"):
                n = None
                if poll:
                    try: n = len(json.loads(poll)["options"])
                    except Exception: n = None
                out[slug] = n
        finally:
            c.close()
        _slugs.update(t=time.time(), v=out)
    return _slugs["v"]

def bump(con, slug, d):
    con.execute("INSERT INTO daily VALUES(?,?,?) ON CONFLICT(day,slug) DO UPDATE SET n=n+?",
                (time.strftime("%Y-%m-%d", time.gmtime()), slug, d, d))

def snapshot(con, slug):
    rows = dict(((k, n) for k, n in con.execute("SELECT k,n FROM counts WHERE slug=?", (slug,))))
    return {"reactions": {k: rows.get(f"r:{k}", 0) for k in KINDS},
            "poll": [rows.get(f"p:{i}", 0) for i in range(polls().get(slug) or 0)]}

class H(BaseHTTPRequestHandler):
    server_version = "kc-api"
    def log_message(self, *a): pass
    def send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def who(self):
        ip = self.headers.get("X-Real-IP") if self.client_address[0] == "127.0.0.1" else self.client_address[0]
        return hashlib.sha256(f"{salt()}|{ip}|{self.headers.get('User-Agent','')}".encode()).hexdigest()[:24]
    def limited(self, h):
        t = time.time(); L = [x for x in _hits.get(h, []) if t - x < 60]; L.append(t); _hits[h] = L
        if len(_hits) > 5000: _hits.clear()
        return len(L) > 40
    def route(self):
        m = re.match(r"^/api/n/([^/]+?)(?:/(react|vote))?/?$", urlparse(self.path).path)
        if not m or not SLUG.match(m.group(1)) or m.group(1) not in polls():
            return None
        return m.group(1), m.group(2)
    def do_GET(self):
        r = self.route()
        if not r or r[1]: return self.send(404, {"error": "no"})
        with LOCK:
            con = idb()
            try: self.send(200, snapshot(con, r[0]))
            finally: con.close()
    def do_POST(self):
        r = self.route()
        org = self.headers.get("Origin")
        if not r or not r[1] or (org and urlparse(org).netloc not in HOSTS):
            return self.send(404, {"error": "no"})
        h = self.who()
        if self.limited(h): return self.send(429, {"error": "demasiadas peticiones"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 512: raise ValueError
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self.send(400, {"error": "petición no válida"})
        slug, act = r
        with LOCK:
            con = idb()
            try:
                con.execute("DELETE FROM seen WHERE t<?", (int(time.time()) - 48 * 3600,))
                if act == "react":
                    kind = body.get("kind"); on = bool(body.get("on"))
                    if kind not in KINDS: return self.send(400, {"error": "reacción no válida"})
                    key = f"r:{kind}"
                    has = con.execute("SELECT 1 FROM seen WHERE h=? AND slug=? AND k=?", (h, slug, key)).fetchone()
                    if on and not has:
                        con.execute("INSERT INTO seen VALUES(?,?,?,?)", (h, slug, key, int(time.time())))
                        con.execute("INSERT INTO counts VALUES(?,?,1) ON CONFLICT(slug,k) DO UPDATE SET n=n+1", (slug, key))
                        bump(con, slug, 1)
                    elif not on and has:
                        con.execute("DELETE FROM seen WHERE h=? AND slug=? AND k=?", (h, slug, key))
                        con.execute("UPDATE counts SET n=MAX(n-1,0) WHERE slug=? AND k=?", (slug, key))
                        bump(con, slug, -1)
                else:
                    opt = body.get("option"); total = polls().get(slug) or 0
                    if not isinstance(opt, int) or isinstance(opt, bool) or not 0 <= opt < total:
                        return self.send(400, {"error": "opción no válida"})
                    if not con.execute("SELECT 1 FROM seen WHERE h=? AND slug=? AND k='vote'", (h, slug)).fetchone():
                        con.execute("INSERT INTO seen VALUES(?,?,'vote',?)", (h, slug, int(time.time())))
                        con.execute("INSERT INTO counts VALUES(?,?,1) ON CONFLICT(slug,k) DO UPDATE SET n=n+1", (slug, f"p:{opt}"))
                        bump(con, slug, 1)
                con.commit()
                self.send(200, snapshot(con, slug))
            finally:
                con.close()

if __name__ == "__main__":
    port = int(os.environ.get("GAMENEWS_API_PORT", "8787"))
    os.makedirs(DATA, exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
