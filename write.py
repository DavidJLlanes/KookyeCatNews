import images as imgs
import json, re, sys, unicodedata
from datetime import datetime, timezone
from db import connect, load_config, now
from llm import complete, parse_json
from cluster import norm, tokens, STOP
import os
import style
import writer2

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
- Redacta la noticia directamente (qué ha pasado, quién, cuándo, por qué importa). NO narres lo que publica cada medio («X recoge que…», «ambos medios coinciden…»): atribuye a un medio o persona solo los rumores, las citas y los datos que vengan de una única fuente.
- NO añadas inferencias ni análisis propios («encaja con…», «lo que sugiere…»).
- NO uses verbos que impliquen una decisión o un hecho (retrasar, cancelar, mover, descartar) si las fuentes solo hablan de una estimación, un rumor o lo que dice una persona; usa «según X», «habría» o «cree que».
- NO escribas frases sobre lo que las fuentes no dicen o no detallan («no se ha concretado», «las fuentes no precisan», «habrá que esperar a más datos»). Cuenta solo lo que sí está en ellas.
- No menciones que eres una IA ni hables de 'las fuentes' en abstracto; sí puedes citar al medio ('según Eurogamer').
- Añade «El Duelo del Gato», el formato de debate de la web: "poll": {"question": str, "options": [A, B], "args": [argA, argB]}. «question» (≤100 caracteres, termina en ?) plantea una cuestión de opinión sobre ESTA noticia a la que hay dos bandos razonables (p. ej. «¿Merece la pena?», «¿Acierta la compañía?»). «options»: exactamente 2 posturas enfrentadas, ≤28 caracteres cada una, claras y sin ofender (p. ej. «Sí, acierta» / «No, se equivoca»). «args»: 1 frase de 40-150 caracteres por postura que defienda ese bando razonando SOLO con lo que cuenta tu texto, como lo diría un lector aficionado; sin hechos, cifras ni nombres que no estén en tu texto, sin atacar a personas ni empresas y sin insultos. Las dos posturas deben ser defendibles; no elijas bando tú. Si la noticia no admite debate razonable (p. ej. una desgracia), deja «args» como lista vacía y pon una encuesta simple de 2 a 4 respuestas de ≤35 caracteres.
- "games": lista (máx. 3) con los nombres de los videojuegos o sagas de los que trata la noticia, escritos tal cual aparecen en tu texto o titular. Lista vacía si no trata de un juego concreto (p. ej. una noticia de industria).
- "seo_title": titular para buscadores de 35 a 60 caracteres, con el nombre del juego o la empresa al principio. Mismas reglas que el titular: no afirmes más que las fuentes y atribuye los rumores («según X», «habría»). Sin clickbait ni mayúsculas gritadas.
- "meta": descripción para buscadores de 110 a 155 caracteres que resuma la noticia con hechos del texto, en una o dos frases completas, sin cifras ni nombres que no estén en el texto.
Responde SOLO con JSON: {"title": str, "dek": str (1 frase), "paragraphs": [str], "rumor": bool, "poll": {"question": str, "options": [str], "args": [str]}, "games": [str], "seo_title": str, "meta": str}"""

VERIFIER_SYSTEM = """Eres un VERIFICADOR de hechos, estricto. Recibes unas FUENTES (pueden estar en español o inglés) y un ARTÍCULO en español (titular incluido).
Lista TODAS las afirmaciones factuales que hace el artículo (nombres, fechas, cifras, plataformas, atribuciones, causas, valoraciones).
Para cada una indica "supported": true SOLO si las fuentes lo dicen (se admiten paráfrasis y traducción), y false si no.
Son false: valoraciones o intensificadores que las fuentes no usan; un titular que afirme más que las fuentes (p. ej. dar como hecho
lo que es una estimación o un rumor, o decir que algo se «retrasa» si solo se estima una fecha); atribuciones a una persona o medio
que no constan; datos que las fuentes no contienen.
En "evidence" copia, sin retocarlo, un fragmento corto de las FUENTES que lo respalda (vacío solo en atribuciones a medios).
No incluyas comentarios sobre lo que falta en el artículo ni en las fuentes.
Responde SOLO con JSON: {"claims": [{"claim": str, "supported": bool, "evidence": str}]}"""

SLUG_STOP = {"de", "la", "el", "en", "para", "por", "con", "que", "los", "las", "un", "una", "y", "a", "al", "del", "se",
             "su", "sus", "lo", "es", "ha", "han", "como", "mas", "o", "e"}

def slugify(t, maxlen=64):
    """Slug corto con las palabras clave, sin palabras vacías y cortado siempre en límite de palabra."""
    words = [x for x in norm(t) if x not in SLUG_STOP] or norm(t)
    out = ""
    for x in words:
        cand = x if not out else out + "-" + x
        if len(cand) > maxlen:
            break
        out = cand
    return out or "noticia"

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
        full = a.get("full")
        common = mine & shingles(a["title"] + " " + a["summary"] + (" " + full if full and full != "-" else ""), n)
        if common:
            return sorted(common)[0]
    return None

def copies_source(body, articles, n):
    return find_copy(body, articles, n) is not None

PREDICTION = {"kind": "prediction", "question": "¿Se cumplirá este rumor?", "options": ["Sí, se cumplirá", "No, no se cumplirá", "Ya veremos"]}

def clean_poll(p, text):
    """Encuesta válida o None (una encuesta defectuosa no invalida la noticia)."""
    try:
        q = p["question"].strip(); opts = [o.strip() for o in p["options"] if isinstance(o, str) and o.strip()]
    except Exception:
        return None
    if not (2 <= len(opts) <= 4) or len(set(o.lower() for o in opts)) != len(opts):
        return None
    if not (8 <= len(q) <= 110 and q.endswith("?") and all(len(o) <= 40 for o in opts)):
        return None
    nums = set(re.findall(r"\d{2,}", q + " ".join(opts)))
    if any(n not in text for n in nums):
        return None
    out = {"question": q, "options": opts}
    args = p.get("args") if isinstance(p, dict) else None
    if isinstance(args, list) and len(opts) == 2 and len(args) == 2 and all(isinstance(a, str) for a in args):
        args = [re.sub(r"\s+", " ", a).strip() for a in args]
        ok = all(40 <= len(a) <= 170 for a in args) and args[0].lower() != args[1].lower() and all(len(o) <= 30 for o in opts)
        ok = ok and not any(n not in text for n in set(re.findall(r"\d{2,}", " ".join(args))))
        if ok:
            out["args"] = args          # duelo; si no pasa los filtros, queda como encuesta simple
    return out

def clean_games(g, text):
    """Solo nombres que aparecen literalmente en el titular o el texto (nada inventado)."""
    if not isinstance(g, list):
        return []
    hay = " " + " ".join(norm(text)) + " "
    out = []
    for x in g[:3]:
        if isinstance(x, str) and 2 <= len(x.strip()) <= 60 and " " + " ".join(norm(x.strip())) + " " in hay and x.strip() not in out:
            out.append(x.strip())
    return out

def draft(cfg, arts, extra=""):
    """Pide un borrador al redactor. Devuelve (art, body, frase_copiada|None)."""
    art = parse_json(complete(cfg, "writer", WRITER_SYSTEM, sources_block(arts) + extra))
    body = "\n\n".join(art["paragraphs"])
    st = (art.get("seo_title") or "").strip()
    art["seo_title"] = st if 20 <= len(st) <= 62 else None
    mt = re.sub(r"\s+", " ", (art.get("meta") or "")).strip()
    art["meta"] = mt if 90 <= len(mt) <= 160 else None
    art["games"] = clean_games(art.get("games"), art.get("title", "") + " " + art.get("dek", "") + " " + body)
    art["poll"] = clean_poll(art.get("poll"), body + " " + art.get("title", ""))
    wc = len(body.split())
    if not (60 <= wc <= 350):
        raise ValueError(f"longitud fuera de rango ({wc})")
    return art, body, find_copy(body, arts, cfg["max_shared_ngram"])

META = re.compile(
    r"\bno (?:se )?(?:detall|concret|especific|precis|aclar|mencion|incluy|revel|ofrec|aport|facilit|indic)\w*"
    r"|\bsin (?:detallar|concretar|especificar|precisar)\b|\bqueda por (?:conocer|concretar|aclarar)\b"
    r"|\bhabrá que esperar\b|\bno (?:ha|han) sido (?:confirmad|verificad|detallad)\w*|\bsin confirmar\b"
    r"|\bno aparec\w+ detallad\w+|\bno (?:ha|han) (?:confirmado|comentado|respondido)\b"
    r"|\bno hay (?:confirmaci|informaci|datos|detalles)\w*|\bpor (?:ahora|el momento)\b.*\bno\b"
    r"|\b(?:las|los) (?:dos|tres|cuatro|ambas?|ambos|distintas?|diversas?) (?:fuentes|medios|publicaciones|informaciones)\b"
    r"|\bcoinciden\b|\bfuentes (?:consultadas|disponibles)\b", re.I)

# Frases de relleno sobre lo que las fuentes NO dicen («las guías no detallan el proceso…», «habrá que esperar…»): no aportan nada al lector.
FILLER_META = re.compile(
    r"\bno (?:se )?(?:ha |han )?(?:detall|concret|especific|precis|aclar)\w*|\bsin (?:detallar|concretar|especificar|precisar)\b"
    r"|\bqueda por (?:conocer|concretar|aclarar)\b|\bhabrá que esperar\b|\bno hay (?:confirmaci|informaci|datos|detalles)\w*"
    r"|\bpor (?:ahora|el momento)[^.]*\bno\b|\bno (?:ha|han) (?:comentado|respondido)\b", re.I)

INTENS = {"notable", "historico", "masivo", "espectacular", "impresionante", "enorme", "brutal", "increible",
          "polemico", "rotundo", "apabullante", "demoledor", "fulgurante", "imparable", "mitico", "devastador",
          "sorprendente", "escandaloso", "monumental", "titanico"}
QUOTE = re.compile(r"[«\"“]([^»\"”]{12,})[»\"”]")

def coverage(text, haytoks):
    t = [w for w in norm(text) if w not in STOP and len(w) > 2]
    return (sum(w in haytoks for w in t) / len(t)) if t else 1.0

def verify(cfg, arts, art, body):
    """Devuelve la lista de problemas (vacía = verificado).
    1) El modelo da un veredicto por afirmación; 2) comprobaciones deterministas de lo más arriesgado:
    cifras inventadas, citas literales, intensificadores ausentes de las fuentes y evidencia fabricada."""
    block = sources_block(arts)
    text = "\n".join(x for x in (art["title"], art.get("dek"), art.get("seo_title"), art.get("meta")) if x) + "\n" + body
    ver = parse_json(complete(cfg, "verifier", VERIFIER_SYSTEM, f"FUENTES:\n{block}\n\nARTÍCULO:\n{text}"))
    claims = [c for c in (ver.get("claims") or []) if not META.search(c.get("claim", ""))]
    problems = []
    if not claims:
        problems.append("el verificador no devolvió afirmaciones verificables")
    hay = " " + " ".join(norm(block)) + " "
    haytoks = set(norm(block))
    for c in claims:
        if not c.get("supported"):
            problems.append(f"no respaldada: {c.get('claim', '')[:140]}")
        ev = str(c.get("evidence") or "")
        if len(norm(ev)) >= 3 and coverage(ev, haytoks) < 0.5:
            problems.append(f"evidencia no encontrada en las fuentes: {ev[:100]}")
    mine = norm(text)
    novel_int = sorted({w for w in mine if w in INTENS and w not in haytoks})
    if novel_int:
        problems.append(f"intensificadores que no están en las fuentes: {', '.join(novel_int)}")
    novel_num = sorted({w for w in mine if w.isdigit() and len(w) >= 2 and w not in haytoks})
    if novel_num:
        problems.append(f"cifras que no están en las fuentes: {', '.join(novel_num)}")
    for q in QUOTE.findall(text):
        if (" " + " ".join(norm(q)) + " ") not in hay:
            problems.append(f"cita literal no encontrada en las fuentes: «{q[:80]}»")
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

def low_value(arts, cfg):
    """Palabra clave de poco valor (guías evergreen, Wordle…) en al menos un tercio de los titulares del grupo."""
    if any(a.get("official") for a in arts):      # lo que publica el propio estudio nunca es «guía de terceros»
        return None
    kws = [k.lower() for k in cfg.get("skip_keywords", [])]
    hits = [next((k for k in kws if k in a["title"].lower()), None) for a in arts]
    n = sum(1 for h in hits if h)
    return next((h for h in hits if h), None) if n * 3 >= len(arts) else None

POLL_SYSTEM = """Eres editor de un medio de videojuegos en español. Recibes una noticia ya publicada.
Escribe «El Duelo del Gato», el formato de debate de la web, sobre ESA noticia. Responde con
{"poll": {"question": str, "options": [A, B], "args": [argA, argB]}}. Reglas: «question» (≤100 caracteres, termina en ?) plantea una
cuestión de opinión con dos bandos razonables (p. ej. «¿Merece la pena?», «¿Acierta la compañía?»); «options» son exactamente 2 posturas
enfrentadas de ≤28 caracteres, sin ofender; «args» son 1 frase de 40-150 caracteres por postura que la defienda razonando SOLO con lo que
cuenta el texto, como lo diría un lector aficionado. Sin hechos, cifras ni nombres que no estén en el texto, sin atacar a personas ni
empresas, sin insultos, y sin elegir bando. Si la noticia no admite debate razonable (una desgracia, por ejemplo), deja «args» vacío y
haz una encuesta simple de 2 a 4 respuestas de ≤35 caracteres.
Responde SOLO con JSON."""

def backfill_polls(cfg, limit=5):
    """Noticias publicadas sin encuesta: se genera una (máx. `limit` por ejecución). Un intento fallido deja poll='' y no se repite."""
    if is_peak(cfg):
        return
    con = connect(cfg)
    rows = con.execute("SELECT id,slug,title,dek,body,rumor FROM stories WHERE status='published' AND poll IS NULL "
                       "ORDER BY published_at DESC LIMIT ?", (limit,)).fetchall()
    for r in rows:
        poll = None
        if r["rumor"]:          # los rumores llevan siempre la predicción del lector (sin LLM)
            con.execute("UPDATE stories SET poll=? WHERE id=?", (json.dumps(PREDICTION, ensure_ascii=False), r["id"]))
            print(f"[write] predicción de {r['slug']}: añadida")
            continue
        try:
            out = parse_json(complete(cfg, "writer", POLL_SYSTEM, f"Título: {r['title']}\nSubtítulo: {r['dek']}\n\n{r['body']}"))
            poll = clean_poll(out.get("poll"), r["title"] + " " + r["dek"] + " " + r["body"])
        except Exception as ex:
            print(f"[write] encuesta de {r['slug']}: error {ex}", file=sys.stderr)
        con.execute("UPDATE stories SET poll=? WHERE id=?", (json.dumps(poll, ensure_ascii=False) if poll else "", r["id"]))
        print(f"[write] encuesta de {r['slug']}: {'añadida' if poll else 'no válida'}")
    con.commit()

def backfill_images(cfg):
    """Historias ya publicadas con menos imágenes de las necesarias (sin ninguna, o con una): se intentan completar con las de sus fuentes."""
    con = connect(cfg)
    outdir = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "images")
    need = cfg.get("min_images", 2)
    for s in con.execute("SELECT id,cluster_id,slug,images FROM stories WHERE status='published'").fetchall():
        have = len(json.loads(s["images"] or "[]"))
        if have >= need:
            continue
        arts = [dict(a) for a in con.execute("SELECT * FROM articles WHERE cluster_id=?", (s["cluster_id"],))]
        pics = imgs.pick(arts, outdir, cfg.get("max_images", 2))
        if len(pics) > have:
            con.execute("UPDATE stories SET images=? WHERE id=?", (json.dumps(pics), s["id"]))
        print(f"[write] imágenes de {s['slug']}: {have} -> {max(have, len(pics))}")
    con.commit()

def make_v1(cfg, arts):
    """Redactor clásico (una llamada de redacción + una de verificación, hasta 3 intentos). Devuelve (art, body)."""
    extra, last = "", "sin intentos"
    for attempt in range(3):
        art, body, hit = draft(cfg, arts, extra)
        if hit:
            last = f"coincidencia literal con una fuente: «{hit}»"
            extra = (f"\n\nATENCIÓN: tu borrador anterior copiaba literalmente de las fuentes, por ejemplo: «{hit}». "
                     "Reescribe la pieza entera con otra estructura y otro vocabulario, sin repetir secuencias de "
                     "más de 5 palabras seguidas de las fuentes (nombres propios, cifras y fechas sí pueden coincidir).")
            continue
        m = FILLER_META.search(body)
        if m:                  # relleno sobre lo que falta: se reescribe antes de pagar la verificación
            last = f"frase sobre lo que las fuentes no dicen: «{m.group(0)}»"
            extra = (f"\n\nATENCIÓN: tu borrador anterior incluía frases sobre lo que las fuentes NO dicen o no detallan (por ejemplo «{m.group(0)}»). "
                     "Elimínalas: cuenta solo lo que las fuentes sí dicen, con la mayor concreción posible, sin rellenar con lo que falta.")
            continue
        problems = verify(cfg, arts, art, body)
        if not problems:
            return art, body
        last = "verificación fallida: " + "; ".join(problems)[:1500]
        extra = ("\n\nATENCIÓN: tu borrador anterior contenía afirmaciones SIN respaldo en las fuentes: "
                 + "; ".join(problems)[:600] + ". Reescribe la pieza eliminándolas o suavizándolas "
                 "hasta que digan exactamente lo que dicen las fuentes, y sin comillas ni intensificadores.")
    raise ValueError(last)

def rank_candidates(cfg, con, cutoff):
    """Clusters en cola, los de mejor material primero (fuente oficial, varios dominios, resúmenes con contenido, frescura).
    Con "rank_candidates": false vuelve a ordenarse solo por fecha. Devuelve filas con la clave 'id'."""
    rows = con.execute("""
        SELECT c.id AS id, MAX(a.published) AS newest, COUNT(DISTINCT a.domain) AS doms, MAX(a.official) AS off, SUM(LENGTH(a.summary)) AS summ
        FROM clusters c JOIN articles a ON a.cluster_id=c.id AND a.published>=?
        WHERE c.status='new' AND NOT EXISTS (SELECT 1 FROM stories s WHERE s.cluster_id=c.id)
        GROUP BY c.id""", (cutoff,)).fetchall()
    if not cfg.get("rank_candidates", True):
        return sorted(rows, key=lambda r: -(r["newest"] or 0))
    t = now()
    def score(r):
        return 3 * (r["off"] or 0) + min(r["doms"] or 0, 4) + min((r["summ"] or 0) / 400, 2) + (1 if t - (r["newest"] or 0) < 6 * 3600 else 0)
    return sorted(rows, key=lambda r: (-score(r), -(r["newest"] or 0)))

def run(cfg):
    backfill_images(cfg)
    if is_peak(cfg):
        print("[write] hora punta de la API: se pospone la redacción (las historias quedan en cola)")
        return
    backfill_polls(cfg)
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
    cands = rank_candidates(cfg, con, cutoff)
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
        kw_skip = low_value(arts, cfg)
        if kw_skip:
            con.execute("UPDATE clusters SET status='skipped', reason=? WHERE id=?", (f"poco valor: {kw_skip}", cid))
            print(f"[write] cluster {cid} omitido (poco valor: {kw_skip})")
            continue
        if tried >= cfg.get("max_clusters_per_run", 10):
            print("[write] tope de historias intentadas por ejecución alcanzado")
            break
        dup = is_dup(tokset(*[a["title"] for a in arts]), sets)
        if dup:
            con.execute("UPDATE clusters SET status='duplicate', reason=? WHERE id=?", (f"similar a {dup}", cid))
            print(f"[write] cluster {cid} duplicado de {dup}")
            continue
        min_img = cfg.get("min_images", 2)
        pics = imgs.pick(arts, os.path.join(os.path.dirname(cfg["db_path"]) or ".", "images"), cfg.get("max_images", 3))
        if len(pics) < min_img:
            print(f"[write] cluster {cid} en espera: {len(pics)} imagen(es), se necesitan {min_img}")
            continue  # sigue 'new': puede ganar artículos con imagen
        tried += 1
        try:
            art = body = None
            opinion, wv, audit = "", "v1", None
            if cfg.get("writer_v2"):
                try:
                    art, body, opinion, audit = writer2.make(cfg, con, arts)
                    wv = "v2"
                except Exception as e2:
                    log_reject(cfg, cid, " | ".join(a["title"] for a in arts)[:200], "v2: " + str(e2))
                    print(f"[write] cluster {cid}: writer_v2 falló ({str(e2)[:200]})", file=sys.stderr)
                    if isinstance(e2, writer2.NoMaterial) and not cfg.get("writer_v2_thin_fallback", False):
                        raise           # sin material no se gasta más: el redactor clásico tampoco daría una buena noticia
                    if not cfg.get("writer_v2_fallback", True):
                        raise
                    art = body = None
                    opinion, audit = "", None
            if art is None:
                art, body = make_v1(cfg, arts)
            art, body, opinion = style.clean_piece(art, body, opinion)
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
            "INSERT INTO stories(cluster_id,slug,title,dek,body,sources,rumor,status,created,published_at,images,poll,games,seo_title,meta,opinion,wv,facts)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, slug, art["title"], art.get("dek", ""), body, json.dumps(srcs, ensure_ascii=False),
             1 if art.get("rumor") else 0, "published", t, t, json.dumps(pics),
             json.dumps(PREDICTION if art.get("rumor") else art["poll"], ensure_ascii=False) if (art.get("rumor") or art.get("poll")) else None,
             json.dumps(art.get("games") or [], ensure_ascii=False), art.get("seo_title"), art.get("meta"),
             opinion or None, wv, audit))
        con.execute("UPDATE clusters SET status='done', reason=? WHERE id=?", (why, cid))
        sets.append((slug, tokset(art["title"], art.get("dek", ""), *[a["title"] for a in arts])))
        made += 1
        print(f"[write] publicada: {slug}")
    con.commit()

if __name__ == "__main__":
    run(load_config())
