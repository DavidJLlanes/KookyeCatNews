import json, os, re, time, urllib.request, urllib.error

def complete(cfg, role, system, user, max_tokens=1500, temperature=0.3):
    """role: 'writer' | 'verifier' | 'facts' (este usa model_facts o, si falta, model_writer).
    Proveedor según cfg['provider']: 'deepseek' | 'anthropic'."""
    if os.environ.get("GAMENEWS_MOCK") == "1":
        return _mock(system, user)
    model = cfg.get("model_" + role) or cfg["model_writer"]
    if cfg.get("provider", "deepseek") == "anthropic":
        return _anthropic(model, system, user, max_tokens, cfg, role)
    return _deepseek(cfg, model, system, user, max_tokens, role, temperature)

def _log_usage(cfg, role, model, inp, out, hit=0):
    """Una línea por llamada en data/llm_usage.jsonl (para stats.py). Nunca debe romper la generación."""
    try:
        p = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "llm_usage.jsonl")
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": int(time.time()), "role": role, "model": model, "in": int(inp or 0), "out": int(out or 0), "hit": int(hit or 0)}) + "\n")
    except Exception:
        pass

def _deepseek(cfg, model, system, user, max_tokens, role="writer", temperature=0.3):
    key = os.environ["DEEPSEEK_API_KEY"]
    url = cfg.get("api_base", "https://api.deepseek.com").rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": model, "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},   # el razonamiento viene activado por defecto y se factura como salida
        "temperature": temperature,
    }).encode()
    last = None
    for attempt in range(3):
        req = urllib.request.Request(url, body, {
            "Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            text = (data["choices"][0]["message"].get("content") or "").strip()
            u = data.get("usage") or {}
            _log_usage(cfg, role, model, u.get("prompt_tokens"), u.get("completion_tokens"), u.get("prompt_cache_hit_tokens"))
            if text:
                return text
            last = "respuesta vacía (JSON no válido)"
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"DeepSeek {last}: {e.read()[:200]!r}")
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"DeepSeek falló tras reintentos: {last}")

def _anthropic(model, system, user, max_tokens, cfg=None, role="writer"):
    import anthropic
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": user}])
    if cfg:
        _log_usage(cfg, role, model, getattr(msg.usage, "input_tokens", 0), getattr(msg.usage, "output_tokens", 0))
    return "".join(b.text for b in msg.content if b.type == "text")

def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("sin JSON en la respuesta")
    return json.loads(m.group(0))

def _mock(system, user):
    if "EXTRACTOR DE HECHOS" in system:
        import re as _re
        facts = []
        for t, r in _re.findall(r"Título: (.+)\nResumen: (.+)", user):
            for txt in (t, r):
                facts.append({"fact": txt.strip(), "kind": "hecho", "evidence": " ".join(txt.split()[:20])})
        return json.dumps({"games": [], "rumor": False, "facts": facts})
    if "redactor de Kookye Cat Games" in system:
        p1 = ("La compañía ha confirmado una nueva entrega para su consola de próxima generación, con una ventana de lanzamiento situada en la primavera del año que viene, "
              "según lo comunicado hasta ahora por el propio equipo responsable del proyecto y recogido en la información disponible sobre este anuncio.")
        p2 = ("El anuncio llega después de varias semanas de rumores en la comunidad y se suma al calendario de lanzamientos que ya se perfilaba para esa consola, "
              "donde los aficionados esperaban novedades de las sagas más queridas de la compañía desde hacía bastante tiempo.")
        p3 = ("Queda ahora seguir de cerca los próximos comunicados del estudio, que irá desvelando poco a poco más detalles del proyecto, de su desarrollo y de las plataformas en las que podrá jugarse.")
        return json.dumps({
            "title": "Resumen de prueba generado en modo mock", "dek": "Texto de ejemplo para validar el flujo completo.",
            "paragraphs": [p1, p2, p3],
            "opinion": "Nos parece una noticia que conviene seguir con calma, y esperaremos a tener más datos antes de sacar conclusiones. Mientras tanto, nuestra lista de pendientes sigue creciendo, como siempre.",
            "rumor": False,
            "poll": {"question": "¿Te interesa esta novedad?", "options": ["Sí, me interesa", "No, paso"], "args": ["Es el tipo de novedad que merece la pena seguir de cerca.", "Hay otras cosas más importantes en el calendario ahora mismo."]},
            "games": [], "seo_title": "Resumen de prueba en modo mock: nueva entrega confirmada",
            "meta": "Resumen de prueba generado en modo mock para validar el flujo completo de redacción, verificación y publicación de noticias."})
    if "VERIFICADOR" in system and "OPINIÓN" in system:
        import re as _re
        m = _re.search(r"HECHOS Y CONTEXTO:\nF1 \[\w+\] (.+)", user)
        ev = m.group(1) if m else ""
        return json.dumps({"claims": [{"claim": "afirmación de prueba", "supported": "INVENTADO" not in user, "evidence": ev}],
                           "opinion": {"ok": "OPINION_MALA" not in user, "issues": ["opinión de prueba rechazada"]}})
    if "VERIFICADOR" in system:
        import re as _re
        m = _re.search(r"Título: (.+)", user)   # evidencia literal tomada de las fuentes
        ev = m.group(1) if m else ""
        return json.dumps({"claims": [{"claim": "afirmación de prueba", "supported": "INVENTADO" not in user, "evidence": ev}]})
    return json.dumps({
        "title": "Resumen de prueba generado en modo mock",
        "dek": "Texto de ejemplo para validar el flujo completo.",
        "paragraphs": [
            "Distintos medios coinciden en que la compañía ha confirmado una nueva entrega para su consola de próxima generación, con una ventana de lanzamiento situada en la primavera del año que viene según lo comunicado hasta ahora.",
            "De momento no se han detallado precio, ediciones especiales ni contenido adicional, por lo que habrá que esperar a nuevos comunicados oficiales para conocer el resto de características del proyecto y su calendario definitivo."],
        "rumor": False,
        "poll": {"question": "¿Te interesa esta novedad?", "options": ["Sí, me interesa", "No, paso"], "args": ["Es el tipo de novedad que merece la pena seguir de cerca.", "Hay otras cosas más importantes en el calendario ahora mismo."]},
        "seo_title": "Resumen de prueba en modo mock: nueva entrega confirmada",
        "meta": "Resumen de prueba generado en modo mock para validar el flujo completo de redacción, verificación y publicación de noticias."})
