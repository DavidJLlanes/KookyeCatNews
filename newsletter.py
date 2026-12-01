"""Newsletter semanal con el estilo de la web (HTML apto para email) y envío por la API de MailerLite. Sin IA.

  python newsletter.py preview   genera public/email/semana.html (y las imágenes) para revisarlo en el navegador
  python newsletter.py weekly [--hour 16]   para el cron (con --hour solo actúa a esa hora de Madrid): genera la vista previa + la página de copiado (/email/copiar.html) y te avisa (ALERT_WEBHOOK / ALERT_EMAIL)
  python newsletter.py send      genera y envía la campaña (solo una vez por semana; --force para repetir)

Envío (requiere plan de pago de MailerLite: en el gratuito la API no envía). En /etc/gamenews.env:
  MAILERLITE_API_KEY=...   MAILERLITE_FROM=correo verificado en MailerLite   [MAILERLITE_FROM_NAME=...] [MAILERLITE_GROUP_ID=...]
Cron recomendado (lunes 09:00): cd /var/www/kookyecat.es && set -a && . /etc/gamenews.env && set +a && venv/bin/python newsletter.py send"""
import glob, html, json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from db import connect, load_config

BG, PANEL, TXT, MUT, BLUE, CYAN, LINE = "#05070d", "#0d1117", "#e6edf3", "#8b98a9", "#0a6cff", "#22d3ee", "#1c2433"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
e = lambda t: html.escape(str(t or ""), quote=True)

def _data(cfg, name):
    try:
        return json.load(open(os.path.join(os.path.dirname(cfg["db_path"]) or ".", name), encoding="utf-8"))
    except Exception:
        return {}

def _stories(cfg):
    con = connect(cfg)
    rows = [dict(r) for r in con.execute("SELECT slug,title,dek,published_at FROM stories WHERE status='published' AND published_at>? ORDER BY published_at DESC", (time.time() - 7 * 86400,))]
    try:
        import publish
        order = [sl for sl, _ in publish.top_voted(cfg, 7, 10)]
    except Exception:
        order = []
    rows.sort(key=lambda s: (order.index(s["slug"]) if s["slug"] in order else 99, -s["published_at"]))
    return rows[:7]

def _img(cfg, slug, width):
    """JPEG (los clientes de correo no admiten WebP) a partir de la imagen publicada de la noticia; '' si no hay."""
    out = cfg["output_dir"]
    cand = [f for f in glob.glob(os.path.join(out, "media", slug[:50].strip("-") + "-1-*.webp")) if not f.endswith("-640.webp")]
    if not cand:
        return ""
    dst_dir = os.path.join(out, "email", "img"); os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, f"{slug[:60]}-{width}.jpg")
    if not os.path.exists(dst):
        try:
            from PIL import Image
            im = Image.open(cand[0]).convert("RGB"); h = round(im.height * width / im.width)
            im.resize((width, h)).save(dst, "JPEG", quality=82, optimize=True)
        except Exception:
            return ""
    return f'{cfg["base_url"].rstrip("/")}/email/img/{os.path.basename(dst)}'

def _btn(url, label):
    return (f'<a href="{e(url)}" style="display:inline-block;background:{BLUE};color:#ffffff;text-decoration:none;font:700 13px Arial,Helvetica,sans-serif;'
            f'letter-spacing:.06em;text-transform:uppercase;padding:12px 18px;border-radius:8px">{e(label)}</a>')

def build_email(cfg):
    base = cfg["base_url"].rstrip("/")
    st = _stories(cfg)
    if len(st) < 4:
        return None, None
    now = time.time(); d1, d2 = datetime.fromtimestamp(now - 6 * 86400), datetime.fromtimestamp(now)
    rango = f"{d1.day} de {MESES[d1.month - 1]} al {d2.day} de {MESES[d2.month - 1]} de {d2.year}"
    first = st[0]; hero = _img(cfg, first["slug"], 560)
    cut = lambda t, n: t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"
    sub = f"Resumen semanal: {cut(first['title'], 70)}"
    P = "font-family:Arial,Helvetica,sans-serif"
    def link(s): return f'{base}/noticias/{s["slug"]}/'
    body = (f'<tr><td style="padding:0 24px 8px">'
            + (f'<a href="{e(link(first))}"><img src="{e(hero)}" width="552" alt="{e(first["title"])}" style="display:block;width:100%;max-width:552px;height:auto;border-radius:10px"></a>' if hero else "")
            + f'<h2 style="{P};color:{TXT};font-size:22px;line-height:1.25;margin:16px 0 8px"><a href="{e(link(first))}" style="color:{TXT};text-decoration:none">{e(first["title"])}</a></h2>'
              f'<p style="{P};color:{MUT};font-size:15px;line-height:1.55;margin:0 0 14px">{e(cut(first["dek"], 220))}</p>{_btn(link(first), "Leer la noticia")}</td></tr>')
    rows = ""
    for s in st[1:]:
        im = _img(cfg, s["slug"], 168)
        rows += (f'<tr><td style="padding:14px 24px;border-top:1px solid {LINE}"><table width="100%" cellpadding="0" cellspacing="0" role="presentation"><tr>'
                 + (f'<td width="96" valign="top" style="padding-right:14px"><a href="{e(link(s))}"><img src="{e(im)}" width="96" alt="" style="display:block;width:96px;height:auto;border-radius:8px"></a></td>' if im else "")
                 + f'<td valign="top"><a href="{e(link(s))}" style="{P};color:{TXT};font-size:16px;font-weight:700;line-height:1.3;text-decoration:none">{e(s["title"])}</a>'
                   f'<p style="{P};color:{MUT};font-size:13px;line-height:1.5;margin:6px 0 0">{e(cut(s["dek"], 110))}</p></td></tr></table></td></tr>')
    def block(title, inner):
        return (f'<tr><td style="padding:22px 24px 6px;border-top:1px solid {LINE}"><h3 style="{P};color:{CYAN};font-size:12px;letter-spacing:.14em;text-transform:uppercase;margin:0 0 10px">{e(title)}</h3>{inner}</td></tr>')
    cal = _data(cfg, "cal_hist.json"); t0 = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    week = sorted((g for g in cal.values() if t0 <= g.get("ts", 0) < t0 + 7 * 86400), key=lambda g: g["ts"])[:6]
    extra = ""
    if week:
        li = "".join(f'<tr><td style="{P};color:{CYAN};font-size:13px;font-weight:700;padding:4px 12px 4px 0;white-space:nowrap">{datetime.fromtimestamp(g["ts"], timezone.utc).day} {MESES[datetime.fromtimestamp(g["ts"], timezone.utc).month - 1][:3]}</td>'
                     f'<td style="{P};color:{TXT};font-size:14px;padding:4px 0">{e(g["name"])}</td></tr>' for g in week)
        extra += block("Salen esta semana", f'<table cellpadding="0" cellspacing="0" role="presentation">{li}</table>'
                       f'<p style="margin:10px 0 4px"><a href="{base}/lanzamientos-esta-semana/" style="{P};color:{CYAN};font-size:13px">Ver todos los lanzamientos →</a></p>')
    deals = (_data(cfg, "deals.json").get("v") or [])[:3]
    if deals:
        li = "".join(f'<tr><td style="{P};color:{TXT};font-size:14px;padding:4px 12px 4px 0">{e(x["title"])}</td><td align="right" style="{P};font-size:14px;padding:4px 0;white-space:nowrap">'
                     f'<b style="color:{TXT}">{("%.2f" % x["price"]).replace(".", ",")} €</b> <span style="color:#3ddc84">−{x["cut"]} %</span></td></tr>' for x in deals)
        extra += block("En su mínimo histórico", f'<table width="100%" cellpadding="0" cellspacing="0" role="presentation">{li}</table>'
                       f'<p style="margin:10px 0 4px"><a href="{base}/minimos-historicos/" style="{P};color:{CYAN};font-size:13px">Ver más ofertas →</a></p>')
    try:
        from pages import legal_values
        lv, _ = legal_values(cfg); legal = " · ".join(x for x in (lv["titular"], lv["ciudad"]) if x)
    except Exception:
        legal = ""
    page = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(sub)}</title></head>
<body style="margin:0;padding:0;background:{BG}"><table width="100%" cellpadding="0" cellspacing="0" role="presentation" style="background:{BG}"><tr><td align="center" style="padding:20px 10px">
<table width="600" cellpadding="0" cellspacing="0" role="presentation" style="width:100%;max-width:600px;background:{PANEL};border:1px solid {LINE};border-radius:14px;overflow:hidden">
<tr><td style="padding:22px 24px 14px"><table width="100%" cellpadding="0" cellspacing="0" role="presentation"><tr>
<td width="44" valign="middle"><a href="{base}/"><img src="{base}/assets/img/logo-2x.png" width="38" alt="{e(cfg['site_name'])}" style="display:block;width:38px;height:auto"></a></td>
<td valign="middle" style="{P};color:{TXT};font-size:18px;font-weight:800">{e(cfg['site_name'])}</td></tr></table>
<p style="{P};color:{CYAN};font-size:12px;letter-spacing:.14em;text-transform:uppercase;margin:18px 0 2px">Resumen semanal · {e(rango)}</p>
<p style="{P};color:{MUT};font-size:14px;margin:0">Lo más destacado de la semana en videojuegos.</p></td></tr>
{body}{rows}{extra}
<tr><td align="center" style="padding:22px 24px;border-top:1px solid {LINE}">{_btn(base + "/", "Ver todas las noticias")}</td></tr>
<tr><td style="padding:18px 24px 24px;background:{BG}"><p style="{P};color:{MUT};font-size:12px;line-height:1.6;margin:0">Recibes este correo porque te suscribiste en {e(cfg['base_url'].replace('https://', '').rstrip('/'))}.
<a href="{{$unsubscribe}}" style="color:{CYAN}">Darme de baja</a> · <a href="{base}/privacidad/" style="color:{CYAN}">Privacidad</a><br>{e(legal)}<br>Textos redactados con ayuda de IA a partir de fuentes enlazadas.</p></td></tr>
</table></td></tr></table></body></html>"""
    return sub, page

def preview(cfg):
    sub, page = build_email(cfg)
    if not page:
        print("[newsletter] menos de 4 noticias en la última semana: no se genera"); return None, None
    d = os.path.join(cfg["output_dir"], "email"); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "semana.html"), "w", encoding="utf-8").write(page.replace("{$unsubscribe}", "#"))
    print(f"[newsletter] vista previa: {cfg['base_url'].rstrip('/')}/email/semana.html")
    return sub, page

def weekly(cfg):
    """Modo gratuito: deja el correo listo y avisa. En /email/copiar.html hay un botón que copia el HTML para pegarlo en una campaña «HTML personalizado» de MailerLite."""
    sub, page = preview(cfg)
    if not page:
        return
    base = cfg["base_url"].rstrip("/"); d = os.path.join(cfg["output_dir"], "email")
    P = "font-family:system-ui,Arial,sans-serif"
    open(os.path.join(d, "copiar.html"), "w", encoding="utf-8").write(f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Copiar newsletter</title></head>
<body style="margin:0;background:{BG};color:{TXT};{P};padding:20px"><div style="max-width:640px;margin:0 auto"><h1 style="font-size:22px">Newsletter de esta semana</h1>
<p style="color:{MUT}">Asunto: <b style="color:{TXT}">{e(sub)}</b></p>
<ol style="color:{MUT};line-height:1.7"><li>Pulsa <b>Copiar HTML</b>.</li><li>En MailerLite: <b>Campañas → Crear campaña → Regular</b>, pega el asunto y elige el editor <b>HTML personalizado</b>.</li><li>Pega el código, elige el grupo y envía.</li></ol>
<p><button id="b" style="background:{BLUE};color:#fff;border:0;border-radius:8px;padding:14px 20px;font:700 14px Arial;cursor:pointer">Copiar HTML</button> <a href="{base}/email/semana.html" style="color:{CYAN};margin-left:12px">Ver vista previa</a></p>
<textarea id="h" readonly style="width:100%;height:240px;background:{PANEL};color:{MUT};border:1px solid {LINE};border-radius:8px;padding:10px;font:12px monospace">{html.escape(page)}</textarea>
<script>document.getElementById('b').onclick=function(){{var t=document.getElementById('h');t.select();t.setSelectionRange(0,999999);var ok=function(){{document.getElementById('b').textContent='¡Copiado!'}};
if(navigator.clipboard){{navigator.clipboard.writeText(t.value).then(ok).catch(function(){{document.execCommand('copy');ok()}})}}else{{document.execCommand('copy');ok()}}}};</script></div></body></html>""")
    msg = f"Newsletter lista: {sub}. Cópiala y envíala desde {base}/email/copiar.html"
    print("[newsletter]", msg)
    wh = os.environ.get("ALERT_WEBHOOK", "").strip()
    if wh:
        try:
            urllib.request.urlopen(urllib.request.Request(wh, data=msg.encode(), headers={"Title": "Kookye Cat Games", "Click": f"{base}/email/copiar.html"}), timeout=10).read()
        except Exception as ex:
            print("[newsletter] aviso por webhook fallido:", ex)
    mail = os.environ.get("ALERT_EMAIL", "").strip()
    if mail:
        import shutil, subprocess
        if shutil.which("mail"):
            subprocess.run(["mail", "-s", "Kookye Cat Games: newsletter lista", mail], input=msg.encode(), timeout=20)

def _api(path, key, body):
    req = urllib.request.Request("https://connect.mailerlite.com/api" + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "kc-newsletter"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8") or "{}")

def send(cfg, force=False):
    key, frm = os.environ.get("MAILERLITE_API_KEY", "").strip(), os.environ.get("MAILERLITE_FROM", "").strip()
    if not key or not frm:
        sys.exit("Faltan MAILERLITE_API_KEY y/o MAILERLITE_FROM (correo verificado en MailerLite) en el entorno")
    marker = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "newsletter_sent.json")
    week = time.strftime("%G-W%V")
    if not force and _data(cfg, "newsletter_sent.json").get("week") == week:
        print(f"[newsletter] ya enviada esta semana ({week})"); return
    sub, page = preview(cfg)
    if not page:
        return
    emails = {"subject": sub, "from_name": os.environ.get("MAILERLITE_FROM_NAME", cfg["site_name"]), "from": frm, "content": page}
    body = {"name": f"Resumen semanal {week}", "type": "regular", "emails": [emails]}
    if os.environ.get("MAILERLITE_GROUP_ID"):
        body["groups"] = [os.environ["MAILERLITE_GROUP_ID"]]
    try:
        cid = (_api("/campaigns", key, body).get("data") or {}).get("id")
        _api(f"/campaigns/{cid}/schedule", key, {"delivery": "instant"})
    except urllib.error.HTTPError as ex:
        sys.exit(f"[newsletter] MailerLite respondió HTTP {ex.code}: {ex.read()[:400]!r}")
    json.dump({"week": week, "t": int(time.time()), "campaign": cid}, open(marker, "w"))
    print(f"[newsletter] campaña {cid} enviada")

def _hora_ok(h):
    """True si ahora son las `h` en punto en Madrid (el cron se lanza a dos horas UTC y así vale para horario de verano e invierno)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Europe/Madrid")).hour == int(h)
    except Exception:
        return True

if __name__ == "__main__":
    cfg = load_config(os.environ.get("GAMENEWS_CONFIG", "config.json"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if "--hour" in sys.argv and not _hora_ok(sys.argv[sys.argv.index("--hour") + 1]):
        sys.exit(0)
    if cmd == "send": send(cfg, "--force" in sys.argv)
    elif cmd == "weekly": weekly(cfg)
    else: preview(cfg)
