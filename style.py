"""Pulido de estilo SIN IA (coste cero): quita muletillas, arregla espacios y puntuación y calcula los arranques recientes
para pedirle al redactor que no los repita. No cambia el significado: solo elimina fórmulas de relleno y arregla la forma."""
import re

FILLERS = [
    r"cabe (?:destacar|se[ñn]alar|mencionar|recordar|resaltar) que\s+",
    r"es importante (?:se[ñn]alar|destacar|recordar|mencionar|resaltar) que\s+",
    r"(?:no )?hay que olvidar que\s+",
    r"en definitiva,\s*",
    r"en resumen,\s*",
    r"sin duda alguna,?\s*",
    r"sin lugar a dudas,?\s*",
    r"sin duda,?\s*",
    r"como no pod[ií]a ser de otra manera,?\s*",
    r"en el (?:mundo|universo) de los videojuegos,\s*",
    r"hoy en d[ií]a,?\s*",
]
_FILL = re.compile(r"(?i)\b(?:" + "|".join(FILLERS) + r")")
_SENT = re.compile(r"(^|(?<!\.\.)[.!?¿¡]\s+)([a-záéíóúñü])")   # tras «...» no se pone mayúscula

def _cap(t):
    return _SENT.sub(lambda m: m.group(1) + m.group(2).upper(), t)

def tidy(t):
    """Espacios, signos y mayúsculas iniciales."""
    t = re.sub(r"[ \t ]+", " ", t or "").strip()
    t = re.sub(r"\s+([,.;:!?)])", r"\1", t)
    t = re.sub(r"([,;:])(?=[^\s\d,;:\"»”)/])", r"\1 ", t)
    t = re.sub(r"\.{4,}", "…", t)
    t = re.sub(r"(?<!\.)\.\.(?!\.)", ".", t)
    t = re.sub(r"([!?])\1+", r"\1", t)
    return _cap(t)

def strip_fillers(t):
    return _cap(_FILL.sub("", t or ""))

def clean_piece(art, body, opinion=""):
    """Devuelve (art, body, opinion) con el pulido aplicado. Solo toca forma, nunca datos."""
    paras = [tidy(strip_fillers(p)) for p in body.split("\n\n") if p.strip()]
    body = "\n\n".join(p for p in paras if p)
    art["title"] = tidy(strip_fillers(art["title"])).rstrip(".")
    if art.get("dek"):
        d = tidy(strip_fillers(art["dek"]))
        art["dek"] = d if d.endswith((".", "!", "?", "…", "»")) else d + "."
    return art, body, tidy(strip_fillers(opinion)) if opinion else ""

def _first(t, n):
    w = re.findall(r"[\wáéíóúñüÁÉÍÓÚÑÜ]+", (t or "").lower())
    return " ".join(w[:n])

def recent_openings(con, n=8):
    """Arranques (4 primeras palabras) de los titulares y de las opiniones de las últimas noticias, para no repetirlos."""
    try:
        rows = con.execute("SELECT title,opinion FROM stories WHERE status='published' ORDER BY published_at DESC LIMIT ?", (n,)).fetchall()
    except Exception:
        return [], []
    titles = list(dict.fromkeys(x for x in (_first(r["title"], 4) for r in rows) if x))
    ops = list(dict.fromkeys(x for x in (_first(r["opinion"], 4) for r in rows if r["opinion"]) if x))
    return titles[:6], ops[:5]
