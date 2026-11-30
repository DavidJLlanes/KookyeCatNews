import json, re, sys
from datetime import datetime, timezone
from db import connect, load_config, now
from llm import complete, parse_json
from cluster import norm, tokens

WRITER_SYSTEM = """Eres redactor de un medio de videojuegos en español de España.
Recibes varias fuentes sobre la MISMA noticia. Escribe una pieza ORIGINAL que las sintetice.
Reglas estrictas:
- Usa SOLO hechos presentes en las fuentes. No inventes datos, fechas, cifras, citas ni opiniones.
- Si las fuentes se contradicen, indícalo o deja fuera el dato dudoso.
- No copies frases ni estructura de ninguna fuente: redacta con tus propias palabras.
- Si la información es un rumor o filtración, dilo claramente en el texto y marca rumor=true.
- Extensión: 100-220 palabras en 2-4 párrafos. Tono informativo, neutro, sin clickbait.
- No menciones que eres una IA ni hables de 'las fuentes' en abstracto; sí puedes citar al medio ('según Eurogamer').
Responde SOLO con JSON: {"title": str, "dek": str (1 frase), "paragraphs": [str], "rumor": bool}"""

VERIFIER_SYSTEM = """Eres un VERIFICADOR de hechos. Recibes unas FUENTES y un ARTÍCULO.
Comprueba que CADA afirmación factual del artículo (nombres, fechas, cifras, plataformas, atribuciones)
está respaldada por las fuentes. Marca como no respaldada cualquier cosa que no aparezca en ellas.
Responde SOLO con JSON: {"supported": bool, "unsupported_claims": [str]}"""

def slugify(t):
    s = "-".join(norm(t))[:70].strip("-")
    return s or "noticia"

def shingles(text, n):
    w = norm(text)
    return {" ".join(w[i:i+n]) for i in range(len(w) - n + 1)}

def find_copy(body, articles, n):
    """Devuelve la primera secuencia de n palabras que el texto comparte con alguna fuente (o None)."""
    mine = shingles(body, n)
    for a in articles:
        common = mine & shingles(a["title"] + " " + a["summary"], n)
        if common:
            return sorted(common)[0]
    return None

def copies_source(body, articles, n):
    return find_copy(body, articles, n) is not None

def draft(cfg, arts, extra=""):
    """Pide un borrador al redactor. Devuelve (art, body, frase_copiada|None)."""
    art = parse_json(complete(cfg, "writer", WRITER_SYSTEM, sources_block(arts) + extra))
    body = "\n\n".join(art["paragraphs"])
    wc = len(body.split())
    if not (60 <= wc <= 350):
        raise ValueError(f"longitud fuera de rango ({wc})")
    return art, body, find_copy(body, arts, cfg["max_shared_ngram"])

def sources_block(arts):
    out = []
    for i, a in enumerate(arts, 1):
        out.append(f"[{i}] {a['source']} ({a['domain']})\nTítulo: {a['title']}\nResumen: {a['summary']}")
    return "\n\n".join(out)

def eligible(arts, cfg):
    domains = {a["domain"] for a in arts}
    if any(a["official"] for a in arts):
        return True, "fuente oficial"
    if len(domains) >= cfg["min_domains"]:
        return True, f"{len(domains)} dominios"
    return False, "una sola fuente no oficial"

def held_by_topic(arts, cfg):
    blob = " ".join(a["title"] + " " + a["summary"] for a in arts).lower()
    return next((k for k in cfg["hold_keywords"] if k in blob), None)

def is_peak(cfg, dt=None):
    """Horas punta de DeepSeek: lun-vie, rangos UTC de cfg['peak_hours_utc']. No contempla festivos chinos (se trata como punta: lado seguro)."""
    if not cfg.get("avoid_peak"):
        return False
    dt = dt or datetime.now(timezone.utc)
    if dt.weekday() > 4:
        return False
    return any(a <= dt.hour < b for a, b in cfg.get("peak_hours_utc", []))

def tokset(*texts):
    out = set()
    for t in texts:
        out |= tokens(t)
    return out

def is_dup(tk, sets, shared_min=4, contain=0.5):
    """Devuelve el slug de una noticia reciente sobre lo mismo, o None."""
    for slug, st in sets:
        inter = len(tk & st)
        if inter >= shared_min and inter / max(1, min(len(tk), len(st))) >= contain:
            return slug
    return None

def recent_sets(con, hours):
    rows = con.execute("SELECT slug,title,dek,sources FROM stories WHERE status='published' AND published_at>=?",
                       (now() - hours * 3600,)).fetchall()
    return [(r["slug"], tokset(r["title"], r["dek"], *[x["title"] for x in json.loads(r["sources"])])) for r in rows]

def run(cfg):
    if is_peak(cfg):
        print("[write] hora punta de la API: se pospone la redacción (las historias quedan en cola)")
        return
    con = connect(cfg)
    day_ago = now() - 86400
    done_today = con.execute(
        "SELECT COUNT(*) FROM stories WHERE status='published' AND published_at>=?",
        (day_ago,)).fetchone()[0]
    budget = min(cfg["max_per_run"], cfg["max_per_day"] - done_today)
    if budget <= 0:
        print("[write] tope diario alcanzado")
        return
    cutoff = now() - cfg["window_hours"] * 3600
    cands = con.execute("""
        SELECT c.id FROM clusters c
        WHERE c.status='new' AND NOT EXISTS (SELECT 1 FROM stories s WHERE s.cluster_id=c.id)
        ORDER BY (SELECT MAX(published) FROM articles WHERE cluster_id=c.id) DESC""").fetchall()
    made = 0
    sets = recent_sets(con, cfg.get("dedupe_hours", 72))
    for row in cands:
        if made >= budget:
            break
        cid = row["id"]
        arts = [dict(a) for a in con.execute(
            "SELECT * FROM articles WHERE cluster_id=? AND published>=?", (cid, cutoff))]
        if not arts:
            continue
        ok, why = eligible(arts, cfg)
        if not ok:
            continue  # sigue 'new': puede ganar fuentes en próximas ejecuciones
        kw = held_by_topic(arts, cfg)
        if kw:
            con.execute("UPDATE clusters SET status='held', reason=? WHERE id=?",
                        (f"tema sensible: {kw}", cid))
            print(f"[write] cluster {cid} retenido ({kw})")
            continue
        dup = is_dup(tokset(*[a["title"] for a in arts]), sets)
        if dup:
            con.execute("UPDATE clusters SET status='duplicate', reason=? WHERE id=?", (f"similar a {dup}", cid))
            print(f"[write] cluster {cid} duplicado de {dup}")
            continue
        try:
            art, body, hit = draft(cfg, arts)
            if hit:  # un reintento indicando la frase exacta que se copió
                art, body, hit = draft(cfg, arts, (
                    f"\n\nATENCIÓN: tu borrador anterior copiaba literalmente de las fuentes, por ejemplo: «{hit}». "
                    "Reescribe la pieza entera con otra estructura y otro vocabulario, sin repetir secuencias de "
                    "más de 5 palabras seguidas de las fuentes (los nombres propios, cifras y fechas sí pueden coincidir)."))
                if hit:
                    raise ValueError(f"coincidencia literal con una fuente: «{hit}»")
            ver = parse_json(complete(
                cfg, "verifier", VERIFIER_SYSTEM,
                f"FUENTES:\n{sources_block(arts)}\n\nARTÍCULO:\n{art['title']}\n{body}"))
            if not ver.get("supported") or ver.get("unsupported_claims"):
                raise ValueError(f"verificación fallida: {ver.get('unsupported_claims')}")
            dup = is_dup(tokset(art["title"], art.get("dek", "")), sets)
            if dup:
                con.execute("UPDATE clusters SET status='duplicate', reason=? WHERE id=?", (f"similar a {dup}", cid))
                print(f"[write] cluster {cid} duplicado de {dup} (tras redactar)")
                continue
        except Exception as e:
            con.execute("UPDATE clusters SET status='rejected', reason=? WHERE id=?",
                        (str(e)[:300], cid))
            print(f"[write] cluster {cid} rechazado: {e}", file=sys.stderr)
            continue
        slug = slugify(art["title"])
        if con.execute("SELECT 1 FROM stories WHERE slug=?", (slug,)).fetchone():
            slug = f"{slug}-{cid}"
        srcs = [{"name": a["source"], "url": a["url"], "title": a["title"]} for a in arts]
        t = now()
        con.execute(
            "INSERT INTO stories(cluster_id,slug,title,dek,body,sources,rumor,status,created,published_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (cid, slug, art["title"], art.get("dek", ""), body, json.dumps(srcs, ensure_ascii=False),
             1 if art.get("rumor") else 0, "published", t, t))
        con.execute("UPDATE clusters SET status='done', reason=? WHERE id=?", (why, cid))
        sets.append((slug, tokset(art["title"], art.get("dek", ""), *[a["title"] for a in arts])))
        made += 1
        print(f"[write] publicada: {slug}")
    con.commit()

if __name__ == "__main__":
    run(load_config())
