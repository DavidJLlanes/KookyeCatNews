"""writer_v2: redacción en 3 llamadas (hechos → redacción con la voz de la web → verificación) con material más amplio.

  1. facts     (model_facts, por defecto el del redactor): extrae HECHOS atómicos de las fuentes (con el texto completo si se pudo
               descargar) y cada uno con una evidencia literal; las comprobaciones deterministas descartan los que no están en las fuentes.
  2. writer    : redacta SOLO con esos hechos + contexto propio (IGDB, OpenCritic, ofertas, noticias anteriores). Voz «gamer veterano»
               en un bloque aparte, «Lo que pensamos», en primera persona del plural.
  3. verifier  : contrasta cada afirmación del texto con la lista de hechos y juzga la opinión. Si la opinión no pasa, se publica sin ella.

Se activa con "writer_v2": true en config.json. Si falla y "writer_v2_fallback" es true (por defecto), write.py usa el redactor clásico."""
import json, os, re, sys
from llm import complete, parse_json
from cluster import norm
import fulltext, gamectx, style

class NoMaterial(ValueError):
    """Las fuentes no dan para una noticia: no se gasta más en ella."""

def _w():
    import write
    return write

FACTS_SYSTEM = """Eres el EXTRACTOR DE HECHOS de un medio de videojuegos. Recibes varias FUENTES sobre la MISMA noticia (titular, resumen y, si se pudo, texto), en español o inglés.
Extrae SOLO hechos que las fuentes digan, como frases sueltas en español de España:
- Cada hecho es UNA afirmación atómica (quién, qué, cuándo, plataforma, cifra, precio con su moneda, atribución). Conserva exactos nombres, fechas, cifras y atribuciones.
- REFORMULA cada hecho con tus propias palabras y otra estructura de frase: NO copies frases ni secuencias de más de 4 palabras seguidas de las fuentes (aunque estén en español). Solo «evidence» es literal.
- «evidence»: copia SIN retocar, en el idioma original, un fragmento de 4 a 25 palabras de las fuentes que respalda el hecho.
- «kind»: «hecho» (lo confirma la fuente), «rumor» (filtración o rumor), «opinion» (estimación u opinión de una persona o medio: el hecho debe empezar atribuyéndola, p. ej. «Según X, …») o «cita» (declaración: parafraséala sin comillas y atribúyela).
- Prioriza lo que dicen las fuentes oficiales. Si dos fuentes se contradicen en un dato, deja ese dato fuera.
- NO incluyas inferencias, análisis, conocimiento propio, publicidad, llamadas a la acción ni lo que las fuentes no dicen.
- Máximo 24 hechos, del más importante al menos.
- «games»: hasta 3 nombres de videojuegos o sagas de los que trata la noticia, tal cual aparecen en las fuentes (lista vacía si no trata de un juego concreto).
- «rumor»: true si la noticia en conjunto es un rumor o filtración.
Responde SOLO con JSON: {"games": [str], "rumor": bool, "facts": [{"fact": str, "kind": "hecho|rumor|opinion|cita", "evidence": str}]}"""

WRITER2_SYSTEM = """Eres el redactor de Kookye Cat Games, un medio de videojuegos en español de España. Recibes una lista de HECHOS ya extraídos y comprobados de varias fuentes, y a veces un CONTEXTO con datos propios de la web. Escribe una pieza ORIGINAL, clara y bien contada.

REGLAS DEL TEXTO DE HECHOS (estrictas):
- Usa SOLO lo que dicen los HECHOS y el CONTEXTO. No inventes datos, fechas, cifras, plataformas, citas ni atribuciones. Sin comillas.
- Redacta con tus palabras y estructura propias: no sigas el orden de los hechos si cuenta mejor otro. Los hechos pueden estar muy cerca de la redacción original de las fuentes: NUNCA copies de un hecho una secuencia de más de 5 palabras seguidas (salvo nombres propios, cifras y fechas); cambia la estructura de la frase y el vocabulario.
- Si es un rumor, filtración o estimación, dilo claramente («según X», «habría», «se rumorea»), marca rumor=true y no uses verbos de hecho consumado (retrasar, cancelar, mover, descartar).
- Cuenta qué ha pasado, quién, cuándo y por qué importa. NO narres lo que publica cada medio («X recoge que…», «ambos medios coinciden…»): atribuye a un medio o persona solo los rumores, las citas y los datos que vengan de una única fuente.
- El CONTEXTO (estudio, nota de la crítica, precio, noticias anteriores de esta web) puede ir en un párrafo propio si ayuda a situar la noticia. No lo uses para afirmar más de lo que dice.
- Sin intensificadores ni valoraciones (histórico, brutal, espectacular, polémico…) en el texto de hechos, y sin análisis ni inferencias propias: eso va, y solo como opinión, en «opinion».
- NO escribas frases sobre lo que las fuentes no dicen («no se ha concretado», «habrá que esperar a más datos»).
- No menciones que eres una IA ni hables de «los hechos» o «las fuentes» en abstracto; sí puedes citar al medio («según Eurogamer»).
- El titular no puede afirmar más que los hechos: los rumores o estimaciones se atribuyen («según X», «habría»).
- Estilo: frases claras y directas, vocabulario de aficionado que conoce el tema, sin relleno ni muletillas («cabe destacar», «en definitiva», «sin duda», «es importante señalar»).
- Extensión: la que se te indique en cada petición, repartida en los párrafos pedidos.

«LO QUE PENSAMOS» (campo «opinion»; opcional):
- 2-3 frases (entre 25 y 65 palabras) en primera persona del plural, con la voz de la web: un jugador veterano que ha pasado por todas las consolas, serio, con ligeros toques de humor seco. Una ironía suave como mucho; nada de chistes forzados, memes ni exclamaciones, y ni pedante ni listillo.
- Postura: nos importa el bolsillo del jugador. Critica los precios que parezcan altos (juegos a precio de lanzamiento elevado, ediciones de lujo, acceso anticipado de pago, DLC), pero SOLO si ese precio aparece en los HECHOS o el CONTEXTO, y cítalo tal cual. Sin dato de precio no hay crítica de precio.
- Si la noticia es buena (juego gratis, oferta, mínimo histórico, mejora), dilo con gusto y sin guasa excesiva.
- Puedes opinar sobre lo que cuentan los hechos (precio, calendario, decisión de la compañía), pero nunca añadir hechos, nombres ni cifras nuevos. Si es un rumor, la opinión es condicional («si se confirma…»).
- PROHIBIDO decir o insinuar que hemos jugado, probado o analizado el juego, o inventar experiencias concretas. Sí se permiten posturas generales («llevamos años viendo cómo suben los precios», «esperaremos a las reseñas»).
- Nada de insultos ni acusar a nadie de mentir, estafar o actuar de mala fe: se critica la decisión, no a las personas.
- Sin humor si la noticia trata de despidos, cierres de estudio, muertes, enfermedades, accidentes o acoso: tono sobrio, o «opinion» vacía.
- Varía el arranque y las expresiones; no repitas siempre la misma fórmula. Si no hay nada que opinar con fundamento, deja «opinion» como cadena vacía ("").
- Tono de ejemplo (inventado; NO lo copies): «Pagar extra por jugar unos días antes que el resto. Nuestra cartera ya ha levantado la mano para no presentarse voluntaria. El juego puede ser buenísimo, pero a ese precio le toca demostrarlo antes de llegar a casa.» / «Gratis y sin letra pequeña, de esas cosas que se agradecen. Que se descargue y se olvide en la biblioteca con los pendientes ya es tradición nuestra.»

OTROS CAMPOS:
- Añade «El Duelo del Gato», el formato de debate de la web: "poll": {"question": str, "options": [A, B], "args": [argA, argB]}. «question» (≤100 caracteres, termina en ?) plantea una cuestión de opinión sobre ESTA noticia a la que hay dos bandos razonables (p. ej. «¿Merece la pena?», «¿Acierta la compañía?»). «options»: exactamente 2 posturas enfrentadas, ≤28 caracteres cada una, claras y sin ofender. «args»: 1 frase de 40-150 caracteres por postura que defienda ese bando razonando SOLO con lo que cuenta tu texto, como lo diría un lector aficionado; sin hechos, cifras ni nombres que no estén en tu texto, sin atacar a personas ni empresas. No elijas bando. Si la noticia no admite debate razonable (p. ej. una desgracia), deja «args» como lista vacía y pon una encuesta simple de 2 a 4 respuestas de ≤35 caracteres.
- "games": lista (máx. 3) con los nombres de los videojuegos o sagas de los que trata la noticia, escritos tal cual aparecen en tu texto o titular. Lista vacía si no trata de un juego concreto.
- "seo_title": titular para buscadores de 35 a 60 caracteres, con el nombre del juego o la empresa al principio. Mismas reglas que el titular. Sin clickbait ni mayúsculas gritadas.
- "meta": descripción para buscadores de 110 a 155 caracteres que resuma la noticia con hechos del texto, en una o dos frases completas, sin cifras ni nombres que no estén en el texto.
Responde SOLO con JSON: {"title": str, "dek": str (1 frase), "paragraphs": [str], "opinion": str, "rumor": bool, "poll": {"question": str, "options": [str], "args": [str]}, "games": [str], "seo_title": str, "meta": str}"""

VERIFIER2_SYSTEM = """Eres un VERIFICADOR de hechos, estricto. Recibes unos HECHOS Y CONTEXTO (F1…, C1…) y un ARTÍCULO en español con TITULAR, ENTRADILLA, SEO, META, TEXTO y, a veces, OPINIÓN.
1) TITULAR, ENTRADILLA, SEO, META y TEXTO: lista TODAS las afirmaciones factuales (nombres, fechas, cifras, plataformas, atribuciones, causas, valoraciones).
Para cada una indica "supported": true SOLO si los HECHOS o el CONTEXTO lo dicen (se admiten paráfrasis), y false si no.
Son false: valoraciones o intensificadores que no aparecen allí; un titular que afirme más que los hechos (dar como hecho lo que es estimación o rumor); atribuciones que no constan; datos que no contienen.
En "evidence" copia, sin retocarlo, un fragmento corto de los HECHOS/CONTEXTO que lo respalda (vacío solo en atribuciones a medios).
2) OPINIÓN (si la hay): NO la trates como hechos. Devuelve "opinion": {"ok": bool, "issues": [str]} con ok=false si: afirma un dato factual (cifra, fecha, nombre, plataforma, acontecimiento) que no está en HECHOS/CONTEXTO; dice o insinúa que se ha jugado, probado o analizado el juego; insulta o acusa de mentir, estafar o mala fe a personas o empresas; hace humor sobre despidos, cierres, muertes, enfermedades, accidentes o acoso; o trata como confirmado un rumor. Una crítica razonada de un precio que SÍ consta en los hechos es válida.
No incluyas comentarios sobre lo que falta.
Responde SOLO con JSON: {"claims": [{"claim": str, "supported": bool, "evidence": str}], "opinion": {"ok": bool, "issues": [str]}}"""

EXPERIENCE = re.compile(r"\b(?:hemos|he|han|has) (?:jugado|probado|analizado|visto|testeado|catado|exprimido)\b|\b(?:jugamos|probamos|analizamos|testeamos)\b|"
                        r"\bnuestras? (?:pruebas|impresiones|an[aá]lisis|horas)\b|\ben nuestra experiencia con (?:este|el|la|ese)\b", re.I)
INSULT = re.compile(r"\b(?:estafa|estafadores?|ladrones?|robo|mentirosos?|miserables?|sinverg[uü]enzas?|idiotas?|est[uú]pid\w+|basura|timo|cobardes?)\b", re.I)
PRICE_TALK = re.compile(r"\b(?:caro|cara|caros|caras|barato|barata|baratos|baratas|precio|precios|euros?|cuesta\w*|abusiv\w+|car[ií]sim\w+|bolsillo|cartera)\b|€", re.I)
PRICE_DATA = re.compile(r"€|euros?|\$|d[oó]lares|precio|gratis|gratuito|oferta|descuento|rebaj|m[ií]nimo hist", re.I)
NARRATE = re.compile(r"\b(?:las|los) (?:dos|tres|cuatro|ambas?|ambos|distintas?|diversas?) (?:fuentes|medios|publicaciones|informaciones)\b|\bcoinciden\b|"
                     r"\bfuentes (?:consultadas|disponibles)\b|\bhabr[aá] que esperar\b", re.I)
FIRST_PL = re.compile(r"\b(?:nos|nuestr[oa]s?|nosotros|\w+(?:amos|emos|imos))\b", re.I)

def target(n):
    """(mín, máx, párrafos) de palabras según la cantidad de hechos disponibles: más material, texto más largo; nunca relleno."""
    if n <= 6:
        return 130, 230, "2-3"
    if n <= 12:
        return 200, 330, "3-4"
    return 280, 450, "4-5"

def sources_block2(arts):
    out = []
    for i, a in enumerate(arts, 1):
        txt = a.get("full")
        out.append(f"[{i}] {a['source']} ({a['domain']}){' · FUENTE OFICIAL' if a.get('official') else ''}\nTítulo: {a['title']}\nResumen: {a['summary']}"
                   + (f"\nTexto: {txt}" if txt and txt != "-" else ""))
    return "\n\n".join(out)

def extract_facts(cfg, arts):
    """(hechos, juegos, rumor). Cada hecho debe traer una evidencia que exista en las fuentes y no puede contener cifras ajenas a ellas."""
    W = _w()
    out = parse_json(complete(cfg, "facts", FACTS_SYSTEM, sources_block2(arts), max_tokens=3500, temperature=0.1))
    hay = set(norm(" ".join(fulltext.text_of(a) for a in arts)))
    facts, dropped = [], 0
    for f in out.get("facts") or []:
        if not isinstance(f, dict):
            continue
        t = re.sub(r"\s+", " ", str(f.get("fact") or "")).strip()
        ev = str(f.get("evidence") or "")
        nums = [w for w in norm(t) if w.isdigit() and len(w) >= 2]
        if len(t) < 15 or len(norm(ev)) < 3 or W.coverage(ev, hay) < 0.7 or any(n not in hay for n in nums):
            dropped += 1
            continue
        kind = f.get("kind") if f.get("kind") in ("hecho", "rumor", "opinion", "cita") else "hecho"
        facts.append({"id": len(facts) + 1, "fact": t, "kind": kind})
    if len(facts) < 3:
        raise NoMaterial(f"poco material: hechos verificables insuficientes ({len(facts)}; descartados {dropped})")
    games = [g.strip() for g in (out.get("games") or []) if isinstance(g, str) and 2 <= len(g.strip()) <= 60][:3]
    rumor = bool(out.get("rumor")) or any(f["kind"] == "rumor" for f in facts)
    return facts[:24], games, rumor

def ref_block(facts, ctx):
    lines = [f"F{f['id']} [{f['kind']}] {f['fact']}" for f in facts]
    lines += [f"C{i} {c}" for i, c in enumerate(ctx, 1)]
    return "\n".join(lines)

def draft(cfg, facts, ctx, rumor, extra="", recent=([], [])):
    """Un borrador del redactor. Devuelve (art, body, opinión). Lanza ValueError si el JSON o la extensión no sirven."""
    W = _w()
    lo, hi, npar = target(len(facts))
    user = ("HECHOS (única base del texto de la noticia):\n" + "\n".join(f"F{f['id']} [{f['kind']}] {f['fact']}" for f in facts)
            + ("\n\nCONTEXTO (datos propios ya comprobados; úsalos solo si ayudan):\n" + "\n".join(f"C{i} {c}" for i, c in enumerate(ctx, 1)) if ctx else "\n\nCONTEXTO: no hay.")
            + f"\n\nLa noticia es {'un RUMOR o filtración (rumor=true)' if rumor else 'información confirmada salvo lo que los hechos marquen como rumor, opinión o estimación'}."
            + f"\nEXTENSIÓN del texto de hechos: entre {lo} y {hi} palabras en {npar} párrafos. Si el material no da para tanto, escribe menos, sin relleno."
            + (f"\nVARIEDAD: no empieces el titular como estos recientes: {'; '.join(recent[0])}." if recent[0] else "")
            + (f"\nVARIEDAD: no empieces «opinion» como estas recientes: {'; '.join(recent[1])}." if recent[1] else "") + extra)
    art = parse_json(complete(cfg, "writer", WRITER2_SYSTEM, user, max_tokens=3000, temperature=0.5))
    paras = [p.strip() for p in (art.get("paragraphs") or []) if isinstance(p, str) and p.strip()]
    if not paras or not str(art.get("title") or "").strip():
        raise ValueError("borrador sin titular o sin párrafos")
    body = "\n\n".join(paras)
    wc = len(body.split())
    if not (max(90, int(lo * 0.7)) <= wc <= int(hi * 1.35)):
        raise ValueError(f"longitud fuera de rango ({wc} palabras; objetivo {lo}-{hi})")
    art["paragraphs"] = paras
    st = (art.get("seo_title") or "").strip()
    art["seo_title"] = st if 20 <= len(st) <= 62 else None
    mt = re.sub(r"\s+", " ", (art.get("meta") or "")).strip()
    art["meta"] = mt if 90 <= len(mt) <= 160 else None
    art["games"] = W.clean_games(art.get("games"), art.get("title", "") + " " + art.get("dek", "") + " " + body)
    art["poll"] = W.clean_poll(art.get("poll"), body + " " + art.get("title", ""))
    op = re.sub(r"\s+", " ", str(art.get("opinion") or "")).strip()
    return art, body, op

def opinion_problems(op, ref_text):
    """Comprobaciones deterministas de «Lo que pensamos»: lista de problemas (vacía = válida)."""
    if not op:
        return []
    out = []
    n = len(op.split())
    if not 15 <= n <= 80:
        out.append(f"longitud de la opinión ({n} palabras)")
    reftoks = set(norm(ref_text))
    novel = sorted({w for w in norm(op) if w.isdigit() and len(w) >= 2 and w not in reftoks})
    if novel:
        out.append("cifras que no están en los hechos: " + ", ".join(novel))
    if EXPERIENCE.search(op):
        out.append("dice o insinúa que se ha jugado o probado el juego")
    if INSULT.search(op):
        out.append("lenguaje insultante o acusatorio")
    if PRICE_TALK.search(op) and not PRICE_DATA.search(ref_text):
        out.append("critica el precio sin que haya dato de precio en los hechos")
    if not FIRST_PL.search(op):
        out.append("no está en primera persona del plural")
    if op.count("!") > 1 or '"' in op or "«" in op:
        out.append("exclamaciones o comillas")
    return out

def det_problems(arts, art, body, facts, ctx):
    """Comprobaciones deterministas del texto de hechos (gratis): intensificadores, cifras y citas ajenos a los hechos y a las fuentes.
    Se ejecutan ANTES de llamar al verificador: un borrador que ya falla aquí no merece pagar su verificación."""
    W = _w()
    reftoks = set(norm(ref_block(facts, ctx)))
    srctxt = " " + " ".join(norm(" ".join(fulltext.text_of(a) for a in arts))) + " "
    facts_text = "\n".join(x for x in (art["title"], art.get("dek"), art.get("seo_title"), art.get("meta")) if x) + "\n" + body
    mine = norm(facts_text)
    out = []
    novel_int = sorted({w for w in mine if w in W.INTENS and w not in reftoks})
    if novel_int:
        out.append("intensificadores que no están en los hechos: " + ", ".join(novel_int))
    novel_num = sorted({w for w in mine if w.isdigit() and len(w) >= 2 and w not in reftoks})
    if novel_num:
        out.append("cifras que no están en los hechos: " + ", ".join(novel_num))
    for q in W.QUOTE.findall(facts_text):
        if (" " + " ".join(norm(q)) + " ") not in srctxt:
            out.append(f"cita literal no encontrada en las fuentes: «{q[:80]}»")
    if NARRATE.search(body):
        out.append("el texto narra qué publica cada medio o habla de «las fuentes» en abstracto")
    m = W.FILLER_META.search(body)
    if m:
        out.append(f"frase de relleno sobre lo que las fuentes no dicen: «{m.group(0)}». Elimínala y concreta lo que sí consta")
    return out

def verify(cfg, arts, art, body, op, facts, ctx):
    """Verificación con el modelo (la llamada cara). Devuelve (problemas del texto de hechos, problemas de la opinión).
    Solo los primeros obligan a reescribir; si la opinión falla, se publica sin ella."""
    W = _w()
    ref = ref_block(facts, ctx)
    text = (f"TITULAR: {art['title']}\nENTRADILLA: {art.get('dek', '')}\nSEO: {art.get('seo_title') or ''}\nMETA: {art.get('meta') or ''}\nTEXTO:\n{body}"
            + (f"\n\nOPINIÓN:\n{op}" if op else ""))
    ver = parse_json(complete(cfg, "verifier", VERIFIER2_SYSTEM, f"HECHOS Y CONTEXTO:\n{ref}\n\nARTÍCULO:\n{text}", max_tokens=3000))
    claims = [c for c in (ver.get("claims") or []) if isinstance(c, dict) and not W.META.search(c.get("claim", ""))]
    problems = []
    if not claims:
        problems.append("el verificador no devolvió afirmaciones verificables")
    reftoks = set(norm(ref))
    for c in claims:
        if not c.get("supported"):
            problems.append(f"no respaldada: {c.get('claim', '')[:140]}")
        ev = str(c.get("evidence") or "")
        if len(norm(ev)) >= 3 and W.coverage(ev, reftoks) < 0.5:
            problems.append(f"evidencia no encontrada en los hechos: {ev[:100]}")
    oproblems = []
    if op:
        o = ver.get("opinion") if isinstance(ver.get("opinion"), dict) else {}
        if o.get("ok") is not True:
            oproblems += [str(x)[:140] for x in (o.get("issues") or ["el verificador no validó la opinión"])]
    return problems, oproblems

def _save_call(cfg):
    """Deja constancia (en llm_usage.jsonl, coste 0) de una llamada al verificador que no hizo falta."""
    try:
        from llm import _log_usage
        _log_usage(cfg, "ahorro:verificador", "-", 0, 0)
    except Exception:
        pass

def make(cfg, con, arts):
    """Pieza completa con el sistema v2. Devuelve (art, body, opinión, auditoría_json). Lanza ValueError si no hay pieza verificable."""
    W = _w()
    fulltext.enrich(cfg, con, arts)
    facts, games, rumor = extract_facts(cfg, arts)
    ctx = gamectx.lines(cfg, con, games, arts[0].get("cluster_id"))
    ref = ref_block(facts, ctx)
    recent = style.recent_openings(con)
    extra, last = "", "sin intentos"
    for attempt in range(3):
        try:
            art, body, op = draft(cfg, facts, ctx, rumor, extra, recent)
        except ValueError as ex:
            last = f"borrador no válido: {ex}"
            extra = f"\n\nATENCIÓN: tu borrador anterior no era válido ({str(ex)[:160]}). Respeta el formato JSON y la extensión pedida."
            continue
        hit = W.find_copy(body, arts, cfg["max_shared_ngram"])
        if hit:
            last = f"coincidencia literal con una fuente: «{hit}»"
            norm_hit = " ".join(norm(hit))
            src = [f"F{f['id']}" for f in facts if norm_hit in " ".join(norm(f["fact"]))]
            extra = (f"\n\nATENCIÓN: tu borrador anterior copiaba literalmente de las fuentes, por ejemplo: «{hit}»"
                     + (f" (esa secuencia está casi igual en {', '.join(src[:4])})" if src else "")
                     + ". Reescribe la pieza entera con otra estructura de frase y otro vocabulario, sin repetir secuencias de más de 5 palabras seguidas "
                     "(nombres propios, cifras y fechas sí pueden coincidir); empieza las frases por otro elemento y junta o separa los hechos de otra forma.")
            continue
        oprob = opinion_problems(op, ref)       # la opinión que ya incumple las reglas se descarta sin pagar su verificación
        if op and oprob:
            print(f"[write] opinión descartada ({'; '.join(oprob)[:200]})")
            op = ""
        dp = det_problems(arts, art, body, facts, ctx)
        if dp:                                    # ya falla sin IA: se reescribe sin gastar la llamada del verificador
            _save_call(cfg)
            last = "comprobación previa fallida: " + "; ".join(dp)[:1500]
            extra = ("\n\nATENCIÓN: tu borrador anterior contenía afirmaciones SIN respaldo en los hechos: " + "; ".join(dp)[:600]
                     + ". Reescribe la pieza eliminándolas o suavizándolas hasta que digan exactamente lo que dicen los hechos, sin comillas ni intensificadores.")
            continue
        problems, oproblems = verify(cfg, arts, art, body, op, facts, ctx)
        if not problems:
            break
        last = "verificación fallida: " + "; ".join(problems)[:1500]
        extra = ("\n\nATENCIÓN: tu borrador anterior contenía afirmaciones SIN respaldo en los hechos: " + "; ".join(problems)[:600]
                 + ". Reescribe la pieza eliminándolas o suavizándolas hasta que digan exactamente lo que dicen los hechos, sin comillas ni intensificadores.")
    else:
        raise ValueError(last)
    if op and oproblems:
        print(f"[write] opinión descartada ({'; '.join(oproblems)[:200]})")
        op = ""
    art["rumor"] = bool(art.get("rumor")) or rumor
    audit = json.dumps({"facts": facts, "ctx": ctx}, ensure_ascii=False)
    return art, body, op, audit
