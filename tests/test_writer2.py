"""Pruebas de writer_v2 sin red: python3 tests/test_writer2.py (usa respuestas simuladas del LLM)."""
import json, os, sys
os.environ["GAMENEWS_MOCK"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import writer2, fulltext
import llm

ARTS = [{"id": 1, "cluster_id": 9, "source": "A", "domain": "a.es", "official": 0, "title": "Nintendo confirma un Zelda para Switch 2", "summary": "Nintendo ha confirmado un nuevo Zelda para Switch 2 en primavera de 2027.", "published": 1, "url": "https://a.es/x"},
        {"id": 2, "cluster_id": 9, "source": "B", "domain": "b.com", "official": 0, "title": "Zelda llegará a Switch 2 en 2027", "summary": "El nuevo Zelda llegará a Switch 2 en la primavera de 2027, según Nintendo.", "published": 1, "url": "https://b.com/x"}]
CFG = {"max_shared_ngram": 10, "db_path": "/tmp/none/x.db", "model_writer": "m", "model_verifier": "v"}

# 1) opiniones: reglas deterministas
ref = "F1 [hecho] El juego cuesta 80 euros en su edición estándar."
ok = "Nos parece caro: 80 euros por el juego base es mucho y esperaremos a las reseñas antes de decidir si merece nuestra cartera."
assert writer2.opinion_problems(ok, ref) == [], writer2.opinion_problems(ok, ref)
assert any("precio" in p for p in writer2.opinion_problems(ok, "F1 [hecho] El juego sale en primavera para Switch 2 con modo cooperativo."))
assert any("cifras" in p for p in writer2.opinion_problems("Nos parece caro: 120 euros es demasiado y esperaremos a las reseñas del juego.", ref))
assert any("jugado" in p for p in writer2.opinion_problems("Lo hemos jugado y nos parece que merece la pena, aunque esperaremos a verlo más tiempo.", ref))
assert any("insult" in p for p in writer2.opinion_problems("Nos parece una estafa a los jugadores y esperaremos a ver qué dice la compañía.", ref))
assert any("primera persona" in p for p in writer2.opinion_problems("Es una noticia curiosa que sin duda dará que hablar durante la próxima semana entera.", ref))
assert writer2.opinion_problems("", ref) == []

# 2) hechos: una evidencia inventada o una cifra ajena a las fuentes se descartan
def fake(cfg, role, system, user, max_tokens=1500, temperature=0.3):
    if "EXTRACTOR" in system:
        return json.dumps({"games": ["Zelda"], "rumor": False, "facts": [
            {"fact": "Nintendo ha confirmado un nuevo Zelda para Switch 2.", "kind": "hecho", "evidence": "Nintendo ha confirmado un nuevo Zelda para Switch 2 en primavera de 2027"},
            {"fact": "Llegará en primavera de 2027.", "kind": "hecho", "evidence": "en la primavera de 2027, según Nintendo"},
            {"fact": "Costará 99 euros en su lanzamiento.", "kind": "hecho", "evidence": "Nintendo ha confirmado un nuevo Zelda"},
            {"fact": "Tendrá modo cooperativo para cuatro jugadores.", "kind": "hecho", "evidence": "modo cooperativo para cuatro jugadores en pantalla dividida"},
            {"fact": "El anuncio lo hizo la propia Nintendo.", "kind": "hecho", "evidence": "llegará a Switch 2 en la primavera de 2027, según Nintendo"}]})
    raise AssertionError(role)
writer2.complete = fake
facts, games, rumor = writer2.extract_facts(CFG, ARTS)
txt = " ".join(f["fact"] for f in facts)
assert "99" not in txt and "cooperativo" not in txt, txt     # cifra ajena y evidencia inventada fuera
assert len(facts) == 3 and games == ["Zelda"] and rumor is False

# 3) pocos hechos → error (el redactor clásico tomará el relevo)
def few(cfg, role, system, user, **k):
    return json.dumps({"games": [], "rumor": False, "facts": [{"fact": "Nintendo ha confirmado un nuevo Zelda para Switch 2.", "kind": "hecho", "evidence": "Nintendo ha confirmado un nuevo Zelda"}]})
writer2.complete = few
try:
    writer2.extract_facts(CFG, ARTS); raise SystemExit("debía fallar")
except ValueError as e:
    assert "insuficientes" in str(e)

# 4) extracción de texto
html = "<html><nav><p>Menú de navegación que no debe salir en el texto final de nada</p></nav><article><p>" + "Primer párrafo con bastante texto para pasar el filtro mínimo. " * 3 + "</p><p>" + "Segundo párrafo distinto con más palabras para llegar al mínimo. " * 4 + "</p><p>Suscríbete a nuestra newsletter para recibir novedades cada semana en tu correo.</p></article></html>"
t = fulltext.extract(html, 5000)
assert "Primer párrafo" in t and "Segundo párrafo" in t and "Menú" not in t and "Suscríbete" not in t
assert len(fulltext.extract(html * 5, 300)) <= 300
assert writer2.target(3) == (130, 230, "2-3") and writer2.target(9)[2] == "3-4" and writer2.target(20)[2] == "4-5"

# 5) estilo sin IA
import style
assert style.strip_fillers("Cabe destacar que el juego llega en 2027. En definitiva, es una buena noticia.") == "El juego llega en 2027. Es una buena noticia."
assert style.tidy("Hola ,mundo  y   más..  fin") == "Hola, mundo y más. Fin"
assert style.tidy("Mira https://x.com/a y 10:30,5") == "Mira https://x.com/a y 10:30,5"
assert style.tidy("a ,b") == "A, b" and style.tidy("Bueno... y ya") == "Bueno... y ya"
art, body, op = style.clean_piece({"title": "Nuevo Zelda confirmado.", "dek": "Llega en 2027"}, "Es importante señalar que sale en 2027 .\n\nOtro párrafo.", "sin duda, nos parece bien")
assert art["title"] == "Nuevo Zelda confirmado" and art["dek"] == "Llega en 2027." and body.startswith("Sale en 2027.") and op == "Nos parece bien", (art, body, op)

# 6) comprobaciones previas al verificador (gratis)
F = [{"id": 1, "fact": "El juego sale en primavera de 2027 para Switch 2.", "kind": "hecho"}, {"id": 2, "fact": "Cuesta 60 euros.", "kind": "hecho"}, {"id": 3, "fact": "Lo desarrolla Nintendo.", "kind": "hecho"}]
good = {"title": "Nuevo juego para Switch 2", "dek": "Sale en 2027."}
assert writer2.det_problems(ARTS, good, "El juego sale en primavera de 2027 y cuesta 60 euros.", F, []) == []
bad = writer2.det_problems(ARTS, good, "Un lanzamiento histórico que costará 90 euros. Ambos medios coinciden en la fecha.", F, [])
assert any("intensificadores" in p for p in bad) and any("cifras" in p for p in bad) and any("narra" in p for p in bad), bad
assert any("cita" in p for p in writer2.det_problems(ARTS, good, "Dijo que «esto es una frase inventada que no consta» ayer.", F, []))
assert any("relleno" in p for p in writer2.det_problems(ARTS, good, "El juego sale en 2027. Las guías no detallan el proceso completo ni los requisitos.", F, []))
assert any("relleno" in p for p in writer2.det_problems(ARTS, good, "Por ahora el estudio todavía no ha dicho nada más sobre el juego.", F, []))
import write as _W
assert _W.low_value([{"title": "Cómo conseguir el coche de John Wick en GTA 6", "official": 0}, {"title": "Cómo convertirte en John Wick en GTA VI", "official": 0}], json.load(open("config.json")))
assert not _W.low_value([{"title": "Cómo conseguir el coche de John Wick en GTA 6", "official": 1}], json.load(open("config.json")))
assert not _W.low_value([{"title": "Nintendo confirma un nuevo Zelda", "official": 0}], json.load(open("config.json")))
assert isinstance(writer2.NoMaterial("x"), ValueError)

# 7) un borrador que falla las comprobaciones previas NO llega al verificador (ahorro) y el siguiente sí
import tempfile, sqlite3, time
from db import connect
tmp = tempfile.mkdtemp()
cfg2 = {"db_path": os.path.join(tmp, "t.db"), "max_shared_ngram": 10, "model_writer": "m", "model_verifier": "v"}
con = connect(cfg2)
calls = {"facts": 0, "writer": 0, "verifier": 0}
real_mock = llm._mock
def counting(cfg, role, system, user, max_tokens=1500, temperature=0.3):
    calls[role] += 1
    out = real_mock(system, user)
    if role == "writer" and calls["writer"] == 1:       # primer borrador: intensificador y cifra ajena a los hechos
        d = json.loads(out); d["paragraphs"][0] += " Es un lanzamiento histórico que costará 90 euros."; return json.dumps(d)
    return out
writer2.complete = counting
art, body, op, audit = writer2.make(cfg2, con, [dict(a, summary=a["summary"]) for a in ARTS])
assert calls == {"facts": 1, "writer": 2, "verifier": 1}, calls
assert "histórico" not in body and op
usage = [json.loads(x) for x in open(os.path.join(tmp, "llm_usage.jsonl"))]
assert [u["role"] for u in usage] == ["ahorro:verificador"], usage      # queda constancia de la verificación ahorrada

# 8) candidatas: primero las de mejor material (oficial / varios dominios), no solo las más recientes
t0 = int(time.time())
def cl(cid, arts_):
    con.execute("INSERT INTO clusters(id,created,status) VALUES(?,?,'new')", (cid, t0))
    for i, (dom, off, summ, age) in enumerate(arts_):
        con.execute("INSERT INTO articles(url,source,domain,official,title,summary,published,fetched,cluster_id) VALUES(?,?,?,?,?,?,?,?,?)",
                    (f"https://{dom}/{cid}/{i}", dom, dom, off, "t", "x" * summ, t0 - age, t0, cid))
cl(101, [("a.es", 0, 30, 60)])                                    # reciente pero flaca: una fuente, resumen casi vacío
cl(102, [("b.es", 0, 500, 7 * 3600), ("c.es", 0, 500, 7 * 3600), ("d.es", 0, 500, 7 * 3600)])   # tres dominios, más antigua
cl(103, [("e.es", 1, 600, 8 * 3600)])                             # fuente oficial
con.commit()
import write
order = [r["id"] for r in write.rank_candidates({}, con, t0 - 48 * 3600)]
assert order[:2] == [103, 102] or order[:2] == [102, 103], order
assert order[-1] == 101, order
assert [r["id"] for r in write.rank_candidates({"rank_candidates": False}, con, t0 - 48 * 3600)][0] == 101

# 9) coincidencia literal: el reintento indica de qué hecho procede la secuencia copiada
cfg3 = {"db_path": os.path.join(tempfile.mkdtemp(), "t.db"), "max_shared_ngram": 10, "model_writer": "m", "model_verifier": "v"}
con3 = connect(cfg3)
seen = []
def copier(cfg, role, system, user, max_tokens=1500, temperature=0.3):
    if role == "writer":
        seen.append(user)
        if len(seen) == 1:
            d = json.loads(real_mock(system, user))
            d["paragraphs"][0] = "Nintendo ha confirmado un nuevo Zelda para Switch 2 en primavera de 2027 y así lo cuenta. " + d["paragraphs"][0]
            return json.dumps(d)
    return real_mock(system, user)
writer2.complete = copier
art, body, op, audit = writer2.make(cfg3, con3, [dict(a) for a in ARTS])
assert len(seen) == 2 and "F1" in seen[1] and "casi igual en" in seen[1], seen[-1][-400:]
print("test_writer2: OK")
