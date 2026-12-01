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
print("test_writer2: OK")
