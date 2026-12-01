#!/usr/bin/env python3
"""API mínima de interacción (reacciones y encuestas). Solo stdlib. Escucha en 127.0.0.1:8787 detrás de Nginx (/api/).
Sin cookies ni cuentas. Para evitar votos repetidos se guarda un hash de IP+navegador con una sal que rota cada día;
esos hashes se borran a las 48 h. Los totales se guardan en data/interact.db.
Encuestas y duelos: un voto por IP y encuesta, permanente (mismo HMAC que abajo).
Votación de desarrolladoras (devs.json): un voto de 1 a 10 por IP y desarrolladora; se guarda HMAC-SHA256(IP) con clave secreta propia, sin cookies."""
import hashlib, hmac, json, os, re, secrets, sqlite3, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import urllib.error, urllib.request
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
    CREATE TABLE IF NOT EXISTS seen(h TEXT, slug TEXT, k TEXT, t INTEGER, PRIMARY KEY(h,slug,k));
    CREATE TABLE IF NOT EXISTS pvotes(h TEXT, slug TEXT, PRIMARY KEY(h,slug));
    CREATE TABLE IF NOT EXISTS want(slug TEXT, h TEXT, t INTEGER, PRIMARY KEY(slug,h));
    CREATE TABLE IF NOT EXISTS aff(day TEXT, path TEXT, store TEXT, n INTEGER DEFAULT 0, PRIMARY KEY(day,path,store));
    CREATE TABLE IF NOT EXISTS devvotes(h TEXT, dev TEXT, score INTEGER, t INTEGER, PRIMARY KEY(h,dev));""")
    return con

_devs = {"m": 0, "v": set()}
def devs():
    """Slugs válidos de devs.json (se relee si el fichero cambia)."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "devs.json")
    try:
        m = os.path.getmtime(p)
        if m != _devs["m"]:
            _devs.update(m=m, v={d["slug"] for d in json.load(open(p, encoding="utf-8"))["devs"]})
    except (OSError, ValueError, KeyError):
        pass
    return _devs["v"]

_rk = {"m": 0, "v": {}}
def rsets():
    """id de ranking -> slugs válidos (rankings.json; 'devs' sale de devs.json). Se relee si cambia."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rankings.json")
    try:
        m = os.path.getmtime(p)
        if m != _rk["m"]:
            _rk.update(m=m, v={r["id"]: {i["slug"] for i in r["items"]} for r in json.load(open(p, encoding="utf-8"))["sets"]})
    except (OSError, ValueError, KeyError):
        pass
    return _rk["v"]

def devkey():
    p = os.path.join(DATA, "api.devkey")
    try:
        return bytes.fromhex(open(p).read().strip())
    except (OSError, ValueError):
        k = secrets.token_bytes(32)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(k.hex())
        return k

def dev_snapshot(con, h, rset="devs"):
    """Votos de un ranking. 'devs' usa las claves sin prefijo; los demás rankings guardan '<id>:<slug>' en la misma tabla."""
    pre = "" if rset == "devs" else rset + ":"
    ok = lambda d: d.startswith(pre) if pre else ":" not in d
    stats = {d[len(pre):]: [n, s] for d, n, s in con.execute("SELECT dev, COUNT(*), SUM(score) FROM devvotes GROUP BY dev") if ok(d)}
    mine = {d[len(pre):]: v for d, v in con.execute("SELECT dev, score FROM devvotes WHERE h=?", (h,)).fetchall() if ok(d)}
    return {"stats": stats, "mine": mine}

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

def _env(name):
    """Variable de entorno o, si no está, la línea NAME=valor de /etc/gamenews.env (el servicio no carga ese archivo)."""
    v = os.environ.get(name, "").strip()
    if v: return v
    try:
        for ln in open("/etc/gamenews.env", encoding="utf-8"):
            ln = ln.strip()
            if ln.startswith("export "): ln = ln[7:]
            if ln.startswith(name + "="): return ln.split("=", 1)[1].strip().strip("'\"")
    except OSError:
        pass
    return ""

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
    def ip(self):
        return (self.headers.get("X-Real-IP") if self.client_address[0] == "127.0.0.1" else self.client_address[0]) or ""
    def dev_who(self):
        return hmac.new(devkey(), self.ip().encode(), hashlib.sha256).hexdigest()[:32]
    def limited(self, h):
        t = time.time(); L = [x for x in _hits.get(h, []) if t - x < 60]; L.append(t); _hits[h] = L
        if len(_hits) > 5000: _hits.clear()
        return len(L) > 40
    def route(self):
        m = re.match(r"^/api/n/([^/]+?)(?:/(react|vote))?/?$", urlparse(self.path).path)
        if not m or not SLUG.match(m.group(1)) or m.group(1) not in polls():
            return None
        return m.group(1), m.group(2)
    def rank_route(self):
        """('devs'|id, es_voto) para /api/devs[/vote] y /api/rank/<id>[/vote]; None si no es de rankings."""
        p = urlparse(self.path).path.rstrip("/")
        if p in ("/api/devs", "/api/devs/vote"):
            return "devs", p.endswith("/vote")
        m = re.match(r"^/api/rank/([a-z0-9-]+)(/vote)?$", p)
        if m and m.group(1) in rsets():
            return m.group(1), bool(m.group(2))
        return None
    def do_GET(self):
        if urlparse(self.path).path.startswith("/api/w/"):
            return self.want()
        rr = self.rank_route()
        if rr and not rr[1]:
            with LOCK:
                con = idb()
                try: self.send(200, dev_snapshot(con, self.dev_who(), rr[0]))
                finally: con.close()
            return
        r = self.route()
        if not r or r[1]: return self.send(404, {"error": "no"})
        with LOCK:
            con = idb()
            try: self.send(200, snapshot(con, r[0]))
            finally: con.close()
    def dev_vote(self, rset="devs"):
        org = self.headers.get("Origin")
        if org and urlparse(org).netloc not in HOSTS:
            return self.send(404, {"error": "no"})
        h = self.dev_who()
        if self.limited("d" + h): return self.send(429, {"error": "demasiadas peticiones"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 256: raise ValueError
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self.send(400, {"error": "petición no válida"})
        dev, score = body.get("dev"), body.get("score")
        valid = devs() if rset == "devs" else rsets().get(rset, set())
        if dev not in valid or not isinstance(score, int) or isinstance(score, bool) or not 1 <= score <= 10:
            return self.send(400, {"error": "voto no válido"})
        with LOCK:
            con = idb()
            try:
                cur = con.execute("INSERT OR IGNORE INTO devvotes VALUES(?,?,?,?)", (h, dev if rset == "devs" else f"{rset}:{dev}", score, int(time.time())))
                con.commit()
                out = dev_snapshot(con, h, rset)
                out["dup"] = cur.rowcount == 0     # ya había votado a esta desarrolladora desde esta IP
                self.send(200, out)
            finally:
                con.close()
    def want(self):
        """«Lo quiero»: un voto por persona y juego (HMAC de la IP, sin guardar la IP). GET → {n, mine}; POST {on} → igual."""
        m = re.match(r"^/api/w/([a-z0-9-]{1,80})/?$", urlparse(self.path).path)
        if not m: return self.send(404, {"error": "no"})
        org = self.headers.get("Origin")
        if org and urlparse(org).netloc not in HOSTS: return self.send(404, {"error": "no"})
        slug, h = m.group(1), self.dev_who()
        if self.limited("w" + h): return self.send(429, {"error": "demasiadas peticiones"})
        on = None
        if self.command == "POST":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 100: raise ValueError
                on = bool(json.loads(self.rfile.read(n) or b"{}").get("on"))
            except Exception:
                return self.send(400, {"error": "petición no válida"})
        with LOCK:
            con = idb()
            try:
                if on is True: con.execute("INSERT OR IGNORE INTO want VALUES(?,?,?)", (slug, h, int(time.time())))
                elif on is False: con.execute("DELETE FROM want WHERE slug=? AND h=?", (slug, h))
                con.commit()
                self.send(200, {"n": con.execute("SELECT COUNT(*) FROM want WHERE slug=?", (slug,)).fetchone()[0],
                                "mine": bool(con.execute("SELECT 1 FROM want WHERE slug=? AND h=?", (slug, h)).fetchone())})
            finally:
                con.close()
    def subscribe(self):
        """Alta en la newsletter vía API de MailerLite (token en /etc/gamenews.env → MAILERLITE_API_KEY, opcional MAILERLITE_GROUP_ID).
        El correo solo se envía a MailerLite; aquí no se guarda nada ni se registra la IP."""
        org = self.headers.get("Origin")
        if org and urlparse(org).netloc not in HOSTS: return self.send(404, {"error": "no"})
        if self.limited("s" + self.who()): return self.send(429, {"error": "Demasiados intentos. Prueba en un minuto."})
        key = _env("MAILERLITE_API_KEY")
        if not key: return self.send(503, {"error": "La newsletter no está disponible ahora mismo."})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 400: raise ValueError
            email = str(json.loads(self.rfile.read(n) or b"{}").get("email") or "").strip().lower()
        except Exception:
            return self.send(400, {"error": "Petición no válida."})
        if not re.match(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s.]{2,}$", email) or len(email) > 254:
            return self.send(400, {"error": "Escribe un correo válido."})
        body = {"email": email}
        gid = _env("MAILERLITE_GROUP_ID")
        if gid: body["groups"] = [gid]
        req = urllib.request.Request("https://connect.mailerlite.com/api/subscribers", data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "kc-api"})
        try:
            urllib.request.urlopen(req, timeout=15).read()
        except urllib.error.HTTPError as ex:
            print("[subscribe] MailerLite HTTP", ex.code, ex.read()[:200], file=sys.stderr)
            return self.send(502 if ex.code != 422 else 400, {"error": "No hemos podido suscribirte. Revisa el correo e inténtalo de nuevo." if ex.code == 422 else "Error temporal. Inténtalo más tarde."})
        except Exception as ex:
            print("[subscribe]", ex, file=sys.stderr)
            return self.send(502, {"error": "Error temporal. Inténtalo más tarde."})
        self.send(200, {"ok": 1})
    def aff_click(self):
        """Contador anónimo de clics en enlaces de compra: solo (día, página, tienda) → n. No se guarda IP, hash ni nada del visitante."""
        org = self.headers.get("Origin")
        if org and urlparse(org).netloc not in HOSTS:
            return self.send(404, {"error": "no"})
        if self.limited("c" + self.who()): return self.send(429, {"error": "demasiadas peticiones"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 300: raise ValueError
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self.send(400, {"error": "petición no válida"})
        path, store = str(body.get("p") or ""), str(body.get("s") or "")
        if not re.match(r"^/[a-z0-9/_-]{0,150}$", path) or store not in ("ig", "am", "otro"):
            return self.send(400, {"error": "no válido"})
        with LOCK:
            con = idb()
            try:
                con.execute("INSERT INTO aff VALUES(?,?,?,1) ON CONFLICT(day,path,store) DO UPDATE SET n=n+1", (time.strftime("%Y-%m-%d", time.gmtime()), path, store))
                con.commit()
            finally:
                con.close()
        self.send(200, {"ok": 1})
    def do_POST(self):
        if urlparse(self.path).path.startswith("/api/w/"):
            return self.want()
        if urlparse(self.path).path.rstrip("/") == "/api/c":
            return self.aff_click()
        if urlparse(self.path).path.rstrip("/") == "/api/s":
            return self.subscribe()
        rr = self.rank_route()
        if rr and rr[1]:
            return self.dev_vote(rr[0])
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
                    # un voto por IP y encuesta/duelo, de forma permanente (HMAC de la IP, sin guardar la IP)
                    if con.execute("INSERT OR IGNORE INTO pvotes VALUES(?,?)", (self.dev_who(), slug)).rowcount:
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
