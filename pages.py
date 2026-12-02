"""Páginas estáticas: transparencia y legales. Las plantillas NO inventan datos: lo que falte en config['legal'] queda
como campos omitidos (no se inventan ni se muestran marcadores). Son plantillas orientativas; conviene que un profesional las revise."""
import html, json, os
import comments as _comm

def e(s):
    return html.escape(str(s or ""), quote=True)


def legal_values(cfg):
    lg = dict(cfg.get("legal") or {})
    vals, missing = {}, []
    for k in ("titular", "email"):
        if not (lg.get(k) or "").strip():
            missing.append(k)
    for k in ("titular", "email", "nif", "domicilio", "ciudad"):
        vals[k] = (lg.get(k) or "").strip()
    vals["pais"] = (lg.get("pais") or "España").strip()
    vals["sitio"] = cfg["site_name"]
    vals["dominio"] = cfg["base_url"].replace("https://", "").replace("http://", "").rstrip("/")
    return vals, missing

def source_names(feeds_path="feeds.json"):
    try:
        with open(feeds_path, encoding="utf-8") as f:
            return [x["name"] for x in json.load(f)["feeds"]]
    except (OSError, ValueError, KeyError):
        return []

def build_pages(cfg):
    v, missing = legal_values(cfg)
    E = {k: e(x) for k, x in v.items()}
    mail = f'<a href="mailto:{E["email"]}">{E["email"]}</a>' if v["email"] else ""
    lugar = ", ".join(x for x in (v["domicilio"] or v["ciudad"], v["pais"]) if x)
    resp = E["titular"] + (f" (NIF {E['nif']})" if v["nif"] else "") + (f", con domicilio en {e(v['domicilio'])}" if v["domicilio"] else (f", con sede en {e(v['ciudad'])}" if v["ciudad"] else ""))
    NL = bool(cfg.get("newsletter_action") or cfg.get("newsletter"))
    NL_BASE = ("<li><strong>Newsletter:</strong> enviarte el resumen semanal de noticias. Base: tu consentimiento (art. 6.1.a RGPD), que das al marcar la casilla y que confirmas por correo (doble confirmación). "
               "Conservamos tu correo hasta que te des de baja, algo que puedes hacer en cualquier momento con el enlace que incluye cada envío.</li>") if NL else ""
    NL_DEST = ("<p>Para la newsletter usamos <strong>MailerLite</strong> (MailerLite Limited, Irlanda, y su matriz MailerLite Inc., EE. UU.) como encargado del tratamiento: guarda tu correo y envía los mensajes. "
               "Solo se contacta con MailerLite al enviar el formulario.</p>") if NL else ""
    COM = bool(_comm.conf(cfg))
    names = source_names()
    lista = "".join(f"<li>{e(n)}</li>" for n in names)

    COM_DATA = ("<li><strong>Si comentas:</strong> para publicar un comentario inicias sesión con tu cuenta de Google o Discord. Recibimos de ese proveedor tu nombre público, tu imagen de perfil y un identificador de tu cuenta; <strong>no recibimos tu contraseña</strong>. "
                "Guardamos esos datos junto con el texto, la fecha y la noticia de cada comentario, y un código irreversible (hash) derivado de tu IP para moderar abusos. Tu nombre, tu imagen y tu comentario son visibles para cualquiera que lea la noticia. "
                "Los comentarios son solo para mayores de 14 años (art. 7 LOPDGDD). Leer los comentarios no requiere iniciar sesión.</li>") if COM else ""
    COM_BASE = ("<li><strong>Comentarios:</strong> ofrecerte la función de comentar que solicitas al iniciar sesión (art. 6.1.b RGPD) y moderar los comentarios y evitar abusos (interés legítimo, art. 6.1.f RGPD). "
                "Conservamos tus datos y comentarios mientras estén publicados. Puedes pedir que borremos tu cuenta de comentarios y tus comentarios escribiendo a " + mail + ".</li>") if COM else ""
    COM_DEST = ("<p>Para comentar usamos <strong>Remark42</strong>, software de código abierto instalado en nuestro propio servidor (subdominio <code>comentarios." + E['dominio'] + "</code>), sin publicidad ni analítica. "
                "El inicio de sesión lo hace <strong>Google</strong> (Google Ireland Limited, con posibles transferencias a EE. UU.) o <strong>Discord</strong> (Discord Inc., EE. UU.), según elijas: solo se contacta con ellos si pulsas su botón y les consta que inicias sesión en este sitio. Consulta su política de privacidad.</p>") if COM else ""
    COM_LEGAL = ("<h2 id=\"comentarios\">Comentarios de los lectores</h2>"
                 "<p>Cada comentario es responsabilidad de quien lo escribe y no refleja la opinión del titular. Para comentar hay que tener al menos 14 años e iniciar sesión con Google o Discord.</p>"
                 "<ul><li>No se admiten insultos, acoso, discriminación, spam, publicidad, datos personales de terceros ni contenidos ilegales o que vulneren derechos de autor.</li>"
                 "<li>Retiramos sin previo aviso los comentarios que incumplan estas normas y podemos bloquear a quien las incumpla de forma reiterada.</li>"
                 "<li>Si ves un comentario ilícito o que vulnere tus derechos, avísanos en " + mail + " indicando la noticia y el comentario; lo revisaremos y, si procede, lo retiraremos con diligencia (art. 16 de la LSSI).</li></ul>") if COM else ""
    pages = {}

    pages["sobre-el-sitio"] = ("Cómo funciona", f"""
<p>{E['sitio']} es un medio de noticias de videojuegos en español que funciona de forma <strong>automatizada y transparente</strong>.
Esto es lo que ocurre entre que un medio publica una noticia y aparece aquí:</p>
<ol>
<li><strong>Vigilamos fuentes.</strong> Revisamos cada pocos minutos los canales públicos (RSS) de medios especializados y de blogs oficiales de las plataformas.</li>
<li><strong>Agrupamos.</strong> Reunimos las informaciones que cuentan lo mismo y descartamos las repetidas.</li>
<li><strong>Exigimos respaldo.</strong> Solo se publica una historia si la cuentan al menos dos medios distintos o si hay una fuente oficial.</li>
<li><strong>Redactamos con IA.</strong> Un modelo de inteligencia artificial escribe un texto propio a partir de los datos de esas fuentes. No copiamos frases.</li>
<li><strong>Verificamos.</strong> Un segundo paso comprueba que lo que se afirma consta en las fuentes y revisa cifras, citas y adjetivos que no estén respaldados.</li>
<li><strong>Ilustramos y citamos.</strong> Cada noticia lleva al menos dos imágenes tomadas de las propias fuentes, con crédito, y enlaza a las fuentes originales, que son las que merecen tu visita para el detalle completo.</li>
</ol>
<h2>Lo que debes saber</h2>
<ul>
<li>Los textos se generan y publican <strong>sin revisión humana previa</strong>. Pueden contener errores.</li>
<li>Los rumores se marcan con la etiqueta <span class="tag">Rumor</span> y se redactan en condicional.</li>
<li>Los temas sensibles (fallecimientos, demandas, acoso, despidos…) no se publican automáticamente.</li>
<li>Cada noticia termina, cuando procede, con un bloque <strong>«Lo que pensamos»</strong>: la opinión de la web, escrita también por la IA. Solo opina sobre lo que cuentan los hechos y las críticas a precios se apoyan en datos de precio de la propia noticia. Nunca decimos que hayamos probado un juego si no es cierto.</li>
<li>Si ves un fallo, <a href="/correcciones/">dínoslo</a> y lo corregimos o retiramos.</li>
</ul>
<h2>Control de calidad y responsable editorial</h2>
<p>El sitio lo dirige {E["titular"]}. Aunque la redacción es automática, el control no lo es: cada semana se revisa a mano una muestra aleatoria de noticias publicadas, se contrastan con sus fuentes y se corrigen o retiran las que fallan. Además, el sistema descarta por sí solo las noticias cuya verificación no supera los controles y las que tratan temas sensibles.</p>
<p>El proceso: primero se extraen los hechos de las fuentes (cada uno con su evidencia), después se redacta la noticia solo con esos hechos y con datos propios ya comprobados, y por último un segundo modelo contrasta cada afirmación con los hechos. Si no la respalda, la noticia no se publica.</p>
<p>Las páginas de lanzamientos, calendario y fichas usan datos de IGDB y de las tiendas; el resumen semanal se compone con las noticias más votadas por los lectores. Los enlaces de compra pueden ser de afiliado y se marcan como tales; contamos sus clics de forma anónima, sin cookies ni datos personales, solo para saber qué páginas son útiles.</p>
<h2>Fuentes que vigilamos</h2>
<ul class="cols">{lista}</ul>
<p class="mut">No estamos afiliados a ninguno de estos medios. Sus marcas y contenidos pertenecen a sus respectivos titulares.</p>
""")

    pages["correcciones"] = ("Correcciones y retirada de contenido", f"""
<p>Como los textos se generan de forma automática, queremos que sea fácil avisarnos de un error.</p>
<h2>Cómo avisar</h2>
<p>Escribe a {mail} indicando la dirección de la noticia y qué dato es incorrecto. Si puedes, añade el enlace que lo demuestra.</p>
<h2>Qué hacemos</h2>
<ul>
<li>Revisamos el aviso y <strong>corregimos o retiramos</strong> la noticia lo antes posible.</li>
<li>Si eres titular de una imagen, un contenido o una marca y quieres que lo retiremos, escríbenos y lo retiraremos.</li>
</ul>
<p class="mut">Aún no hay correcciones registradas.</p>
""")

    pages["contacto"] = ("Contacto", f"""
<p>Para avisos de errores, retirada de contenidos, prensa o cualquier consulta:</p>
<p class="big">{mail}</p>
<p>Si es una corrección, mira antes <a href="/correcciones/">cómo avisarnos</a>.</p>
""")

    pages["aviso-legal"] = ("Aviso legal", f"""
<h2>Titular del sitio</h2>
<ul>
<li><strong>Titular:</strong> {E['titular']}</li>
{('<li><strong>NIF:</strong> ' + E['nif'] + '</li>') if v['nif'] else ''}
<li><strong>{'Domicilio' if v['domicilio'] else 'Ubicación'}:</strong> {e(lugar)}</li>
<li><strong>Correo electrónico:</strong> {mail}</li>
<li><strong>Sitio web:</strong> {E['dominio']}</li>
</ul>
<p>Este aviso se facilita en cumplimiento de la Ley 34/2002, de Servicios de la Sociedad de la Información y de Comercio Electrónico.</p>
<h2>Objeto</h2>
<p>{E['sitio']} ofrece noticias de videojuegos en español elaboradas con ayuda de inteligencia artificial a partir de fuentes enlazadas en cada pieza.</p>
<h2>Propiedad intelectual</h2>
<p>Los textos de este sitio son redacciones propias, elaboradas a partir de datos de fuentes enlazadas. Las imágenes de cada noticia proceden de los canales públicos de esas mismas fuentes, se muestran con crédito y enlace a la fuente de origen y pertenecen a sus titulares. Las marcas, logotipos, nombres de juegos y contenidos de terceros pertenecen a sus respectivos titulares y se citan únicamente con fines informativos. La mascota y la identidad visual de Kookye Cat son propiedad de su autor.</p>
<p><strong>Enlaces de afiliado.</strong> Algunas páginas (ofertas de Steam, más vendidos y fichas de juegos) incluyen botones de compra con enlaces de afiliado de Instant Gaming y Amazon. Si compras a través de ellos podemos recibir una comisión, sin coste adicional para ti; no influye en el precio ni en el contenido de las noticias. Como afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplan los requisitos aplicables.</p>
{COM_LEGAL}<h2>Responsabilidad</h2>
<ul>
<li>Los contenidos se generan automáticamente y se publican sin revisión humana previa. Pese a los controles automáticos, pueden contener errores u omisiones; para cualquier decisión, consulta las fuentes originales.</li>
<li>No nos hacemos responsables de los contenidos de los sitios enlazados ni de su disponibilidad.</li>
<li>Si detectas un contenido incorrecto o que vulnere derechos, escríbenos y lo corregiremos o retiraremos (<a href="/correcciones/">más información</a>).</li>
</ul>
<h2>Enlaces</h2>
<p>Los enlaces a fuentes externas se ofrecen para que el lector pueda contrastar la información. {E['sitio']} no controla esos sitios.</p>
<h2>Legislación aplicable</h2>
<p>Este aviso se rige por la legislación española ({E['pais']}). Para cualquier controversia, las partes se someterán a los juzgados y tribunales que correspondan conforme a la normativa aplicable.</p>
""")

    pages["privacidad"] = ("Política de privacidad", f"""
<h2>Responsable del tratamiento</h2>
<p>{resp}. Contacto: {mail}.</p>
<h2>Qué datos tratamos</h2>
<ul>
<li>{("Hay un formulario de suscripción a la newsletter (tu correo electrónico) y comentarios con inicio de sesión (Google o Discord). Fuera de eso no pedimos datos personales." if NL else "No hay formularios ni registro de usuarios. Solo se tratan datos personales si inicias sesión para comentar (ver más abajo).") if COM else ("Solo hay un formulario: el de suscripción a la newsletter (tu correo electrónico). No hay registro de usuarios ni comentarios." if NL else "<strong>No hay registro, formularios ni comentarios</strong> en este sitio y no pedimos datos personales.")}</li>
{COM_DATA}
<li>Como en cualquier servidor web, el servidor registra de forma automática datos técnicos de cada visita (dirección IP, fecha y hora, página solicitada, navegador).</li>
<li>Si usas las <strong>reacciones o la encuesta</strong> de una noticia, guardamos solo los totales. Para evitar votos repetidos, el servidor calcula un código irreversible (hash) a partir de tu IP y tu navegador junto con una clave secreta que cambia cada día; ese código se borra a las 48 horas y no se vincula a ninguna identidad.</li>
<li>Si <strong>votas en el ranking (desarrolladoras, sagas o consolas)</strong>, guardamos tu puntuación (de 1 a 10) junto con un código irreversible (HMAC con clave secreta) calculado solo a partir de tu IP, para permitir un único voto por IP y desarrolladora. Ese código se conserva mientras dure la votación, no se vincula a ninguna identidad y no se muestra públicamente.</li>
<li>Si nos escribes por correo electrónico, trataremos tu mensaje y tu dirección para responderte.</li>
</ul>
<h2>Para qué y con qué base legal</h2>
<ul>
<li><strong>Registros del servidor:</strong> seguridad y correcto funcionamiento del sitio. Base: interés legítimo (art. 6.1.f RGPD). Se conservan durante un periodo limitado, con rotación periódica, y se analizan de forma agregada (visitas por página, origen general) con la dirección IP anonimizada, sin cookies ni scripts de seguimiento.</li>
<li><strong>Votación en rankings:</strong> garantizar un voto por IP y evitar manipulaciones. Base: interés legítimo (art. 6.1.f RGPD). Puedes pedir que se elimine tu código escribiendo a la dirección de contacto.</li>
<li><strong>Reacciones y encuestas:</strong> impedir votos duplicados y abusos. Base: interés legítimo (art. 6.1.f RGPD). Los códigos se conservan 48 horas.</li>
{NL_BASE}{COM_BASE}<li><strong>Correos que nos envíes:</strong> atender tu consulta. Base: tu consentimiento al escribirnos y el interés legítimo en responderte. Se conservan el tiempo necesario para atenderla.</li>
</ul>
<h2>Destinatarios</h2>
{NL_DEST}{COM_DEST}<p>No cedemos tus datos a terceros salvo obligación legal. El sitio se aloja en un servidor contratado por el titular y no carga recursos de terceros (tipografías, vídeo e imágenes se sirven desde el propio dominio{"; los comentarios también, desde un subdominio nuestro" if COM else ""}).</p>
<h2>Tus derechos</h2>
<p>Puedes ejercer tus derechos de acceso, rectificación, supresión, oposición, limitación y portabilidad escribiendo a {mail}. Si consideras que no se han atendido, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es" rel="noopener">aepd.es</a>).</p>
""")

    if COM:
        pages["cookies"] = ("Política de cookies", f"""
<p><strong>{E['sitio']} no utiliza cookies de publicidad ni de analítica</strong>, ni propias ni de terceros. Solo hay cookies <strong>técnicas</strong> en los comentarios, que se usan para que puedas iniciar sesión y comentar.</p>
<ul>
<li><strong>Comentarios (Remark42, en <code>comentarios.{E['dominio']}</code>):</strong> cookies de sesión y de seguridad (<code>JWT</code> y <code>XSRF-TOKEN</code>) que sirven para mantenerte identificado tras iniciar sesión y proteger el envío de comentarios frente a falsificaciones. Son de nuestro propio dominio, no se usan para seguirte ni para publicidad y son necesarias para el servicio que solicitas, por lo que están exentas de consentimiento (art. 22.2 de la LSSI). Se eliminan al cerrar sesión o al borrar las cookies del navegador.</li>
<li><strong>Inicio de sesión:</strong> si pulsas el botón de Google o de Discord, se abre una ventana de ese proveedor, que puede usar sus propias cookies según su política. Solo ocurre si decides iniciar sesión.</li>
<li>Las tipografías, el vídeo y las imágenes se sirven desde este mismo dominio. No incrustamos contenido de redes sociales ni de otros sitios; los botones de compartir son simples enlaces.</li>
<li>Cuando reaccionas o votas, tu navegador guarda en su almacenamiento local una marca para recordar tu elección en esa noticia. Es información que se queda en tu dispositivo, no se usa para seguirte y la necesita la función que has pedido; puedes borrarla desde los ajustes del navegador.</li>
</ul>
<p>Como solo usamos cookies técnicas, no mostramos un banner de consentimiento. Si en el futuro se añade alguna herramienta con cookies no esenciales, actualizaremos esta página y pediremos tu consentimiento antes de activarla.</p>
""")
    else:
        pages["cookies"] = ("Política de cookies", f"""
    <p><strong>{E['sitio']} no utiliza cookies</strong> propias ni de terceros, ni herramientas de analítica o publicidad, por lo que no es necesario un aviso de consentimiento.</p>
    <ul>
    <li>Las tipografías, el vídeo y las imágenes se sirven desde este mismo dominio.</li>
    <li>No incrustamos contenido de redes sociales ni de otros sitios. Los botones de compartir son simples enlaces: solo se contacta con esa red si pulsas uno.</li>
    <li>Cuando reaccionas o votas, tu navegador guarda en su almacenamiento local una marca para recordar tu elección en esa noticia. Es información que se queda en tu dispositivo, no se usa para seguirte y la necesita la función que has pedido; puedes borrarla desde los ajustes del navegador.</li>
    </ul>
    <p>Si en el futuro se añade alguna herramienta que utilice cookies, actualizaremos esta página y pediremos tu consentimiento antes de activarla.</p>
    """)


    return pages, missing
