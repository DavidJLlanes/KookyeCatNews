import json, re, sys, unicodedata
from datetime import datetime, timezone
from db import connect, load_config, now
from llm import complete, parse_json
from cluster import norm, tokens, STOP
import os

WRITER_SYSTEM = """Eres redactor de un medio de videojuegos en español de España.
Recibes varias fuentes sobre la MISMA noticia. Escribe una pieza ORIGINAL que las sintetice.
Reglas estrictas:
- Usa SOLO hechos presentes en las fuentes. No inventes datos, fechas, cifras, citas ni opiniones.
- Si las fuentes se contradicen, indícalo o deja fuera el dato dudoso.
- No copies frases ni estructura de ninguna fuente: redacta con tus propias palabras.
- Si la información es un rumor o filtración, dilo claramente en el texto y marca rumor=true.
- Extensión: 100-220 palabras en 2-4 párrafos. Tono informativo, neutro, sin clickbait.
- NO uses comillas para citar: no pongas entre comillas traducciones; solo puedes citar literalmente si el texto de la fuente está en español y lo copias idéntico.
- NO uses intensificadores ni valoraciones (notable, histórico, masivo, espectacular, polémico...) salvo que aparezcan en las fuentes. Tampoco cifras, fechas ni plataformas que no estén en ellas.
- El titular no puede afirmar más que las fuentes: si algo es rumor, opinión o estimación de una persona, el titular debe atribuirlo (p. ej. «según X», «habría»).
- NO escribas frases sobre lo que las fuentes no dicen o no detallan («no se ha concretado», «las fuentes no precisan», «habrá que esperar a más datos»). Cuenta solo lo que sí está en ellas.
- No menciones que eres una IA ni hables de 'las fuentes' en abstracto; sí puedes citar al medio ('según Eurogamer').
Responde SOLO con JSON: {"title": str, "dek": str (1 frase), "paragraphs": [str], "rumor": bool}"""

VERIFIER_SYSTEM = """Eres un VERIFICADOR de hechos, estricto. Recibes unas FUENTES y un ARTÍCULO (titular incluido).
Lista TODAS las afirmaciones que el artículo hace (nombres, fechas, cifras, plataformas, atribuciones como «según X», causas,
valoraciones y adjetivos). No omitas ninguna. NO incluyas comentarios sobre lo que falta en el artículo o en las fuentes.
Para CADA afirmación copia LITERALMENTE de las FUENTES, sin traducir ni resumir (máx. 25 palabras), el fragmento que la respalda;
para una atribución a un medio basta con el nombre del medio tal como aparece en las FUENTES.
Si ninguna fuente la respalda con esas palabras exactas, deja "evidence" vacío. Una valoración o intensificador que las fuentes
no usan, una cita entre comillas que no aparece literalmente, o un titular que afirme más que las fuentes, llevan "evidence" vacío.
Responde SOLO con JSON: {"claims": [{"claim": str, "evidence": str}]}"""

def slugify(t):
    s = "-".join(norm(t))[:70].strip("-")
    return s or "noticia"

WORD = re.compile(r"[A-Za-zÀ-ÿ0-9]+")

def toks(text):
    out = []
    for m in WORD.finditer(text):
        w = m.group(0)
        key = "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn")
        out.append((key, w[0].isupper() or w[0].isdigit()))
    return out

def shingles(text, n):
    """Secuencias de n palabras, salvo las compuestas mayormente por nombres propios o cifras (inevitables)."""
    t = toks(text)
    res = set()
    for i in range(len(t) - n + 1):
        win = t[i:i + n]
        if sum(f for _, f in win) / n >= 0.4:
            continue
        res.add(" ".join(k for k, _ in win))
    return res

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

META = re.compile(
    r"\bno (?:se )?(?:detall|concret|especific|precis|aclar|mencion|incluy|revel|ofrec|aport|facilit|indic)\w*"
    r"|\bsin (?:detallar|concretar|especificar|precisar)\b|\bqueda por (?:conocer|concretar|aclarar)\b"
    r"|\bhabrá que esperar\b|\bno (?:ha|han) sido (?:confirmad|verificad|detallad)\w*|\bsin confirmar\b"
    r"|\bno aparec\w+ detallad\w+|\bno (?:ha|han) (?:confirmado|comentado|respondido)\b", re.I)

def evidence_ok(ev, hay):
    """La evidencia puede venir en varios fragmentos (separados por coma, «y», «...» o «;»); cada uno debe existir literalmente en las fuentes."""
    parts = [p for p in re.split(r"\s*(?:\.\.\.|…|;|\||,|\by\b|\be\b)\s*", ev or "") if p.strip()]
    if not parts:
        return False
    for p in parts:
        t = norm(p)
        if not t or (len(t) < 2 and (t[0] in STOP or len(t[0]) <= 2)):
            return False
        if (" " + " ".join(t) + " ") not in hay:
            return False
    return True

def verify(cfg, arts, art, body):
    """Devuelve la lista de problemas (vacía = verificado). Cada afirmación necesita evidencia literal en las fuentes;
    las afirmaciones de ausencia («no se detalla…») no son verificables y se ignoran."""
    block = sources_block(arts)
    ver = parse_json(complete(cfg, "verifier", VERIFIER_SYSTEM,
                              f"FUENTES:\n{block}\n\nARTÍCULO:\n{art['title']}\n{body}"))
    claims = [c for c in (ver.get("claims") or []) if not META.search(c.get("claim", ""))]
    if not claims:
        return ["el verificador no devolvió afirmaciones verificables"]
    hay = " " + " ".join(norm(block)) + " "
    problems = []
    for c in claims:
        if not evidence_ok(c.get("evidence", ""), hay):
            problems.append(f"sin evidencia literal: {c.get('claim', '')[:140]} || evidencia dada: {str(c.get('evidence', ''))[:120]}")
    return problems

def log_reject(cfg, cid, title, reason):
    try:
        path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "rejects.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": now(), "cluster": cid, "title": title, "reason": reason}, ensure_ascii=False) + "\n")
    except OSError:
        pass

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
    tried = 0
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
        if tried >= cfg.get("max_clusters_per_run", 10):
            print("[write] tope de historias intentadas por ejecución alcanzado")
            break
        dup = is_dup(tokset(*[a["title"] for a in arts]), sets)
        if dup:
            con.execute("UPDATE clusters SET status='duplicate', reason=? WHERE id=?", (f"similar a {dup}", cid))
            print(f"[write] cluster {cid} duplicado de {dup}")
            continue
        tried += 1
        try:
            extra, last = "", "sin intentos"
            for attempt in range(3):
                art, body, hit = draft(cfg, arts, extra)
                if hit:
                    last = f"coincidencia literal con una fuente: «{hit}»"
                    extra = (f"\n\nATENCIÓN: tu borrador anterior copiaba literalmente de las fuentes, por ejemplo: «{hit}». "
                             "Reescribe la pieza entera con otra estructura y otro vocabulario, sin repetir secuencias de "
                             "más de 5 palabras seguidas de las fuentes (nombres propios, cifras y fechas sí pueden coincidir).")
                    continue
                problems = verify(cfg, arts, art, body)
                if not problems:
                    break
                last = "verificación fallida: " + "; ".join(problems)[:1500]
                extra = ("\n\nATENCIÓN: tu borrador anterior contenía afirmaciones SIN respaldo en las fuentes: "
                         + "; ".join(problems)[:600] + ". Reescribe la pieza eliminándolas o suavizándolas "
                         "hasta que digan exactamente lo que dicen las fuentes, y sin comillas ni intensificadores.")
            else:
                raise ValueError(last)
            dup = is_dup(tokset(art["title"], art.get("dek", "")), sets)
            if dup:
                con.execute("UPDATE clusters SET status='duplicate', reason=? WHERE id=?", (f"similar a {dup}", cid))
                print(f"[write] cluster {cid} duplicado de {dup} (tras redactar)")
                continue
        except Exception as e:
            con.execute("UPDATE clusters SET status='rejected', reason=? WHERE id=?",
                        (str(e)[:300], cid))
            log_reject(cfg, cid, " | ".join(a["title"] for a in arts)[:200], str(e))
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
