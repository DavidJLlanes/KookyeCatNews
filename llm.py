import json, os, re

def complete(model, system, user, max_tokens=1500):
    if os.environ.get("GAMENEWS_MOCK") == "1":
        return _mock(system, user)
    import anthropic
    client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY
    msg = client.messages.create(
        model=model, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in msg.content if b.type == "text")

def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("sin JSON en la respuesta")
    return json.loads(m.group(0))

def _mock(system, user):
    # Solo para pruebas offline del pipeline.
    if "VERIFICADOR" in system:
        return json.dumps({"supported": "INVENTADO" not in user, "unsupported_claims": []})
    return json.dumps({
        "title": "Resumen de prueba generado en modo mock",
        "dek": "Texto de ejemplo para validar el flujo completo.",
        "paragraphs": [
            "Distintos medios coinciden en que la compañía ha confirmado una nueva entrega para su consola de próxima generación, con una ventana de lanzamiento situada en la primavera del año que viene según lo comunicado hasta ahora.",
            "De momento no se han detallado precio, ediciones especiales ni contenido adicional, por lo que habrá que esperar a nuevos comunicados oficiales para conocer el resto de características del proyecto y su calendario definitivo."],
        "rumor": False})
