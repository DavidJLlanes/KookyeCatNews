# GameNews: agregador de noticias de videojuegos con síntesis y autopublicación

Flujo: RSS → SQLite → agrupación por historia → redacción original (LLM) → verificación (LLM) → HTML estático.

Proveedor de IA: DeepSeek por defecto (`provider` en config.json; también acepta `anthropic`). Redacta `deepseek-flash` y verifica `deepseek-v4-pro`, ambos con el razonamiento desactivado para no pagar tokens de más. Clave en `DEEPSEEK_API_KEY`.

## Controles de calidad (todos automáticos)
1. Solo se publica si la historia tiene 2+ dominios distintos **o** una fuente oficial (`official: true` en feeds.json).
2. Solo se usa título y resumen del feed. No se descarga el artículo completo.
3. Segunda pasada de verificación: cada afirmación debe estar respaldada por las fuentes.
4. Se rechaza si comparte 7+ palabras seguidas con cualquier fuente (`max_shared_ngram`).
5. Temas sensibles (muertes, demandas, despidos, acoso…) quedan **retenidos**, nunca se autopublican (`hold_keywords`).
6. Topes: `max_per_run` y `max_per_day`.
7. Cada noticia enlaza todas sus fuentes, marca los rumores y lleva aviso de redacción con IA.
8. Pausa de emergencia: `touch PAUSE`. Retirar noticia: `python3 run.py unpublish SLUG`.

## Despliegue en el VPS (Contabo)
```bash
cd /var/www/gamenews && pip install -r requirements.txt
export DEEPSEEK_API_KEY=...         # ponla en /etc/gamenews.env, no en el código
# 1) edita config.json (site_name, base_url, output_dir)
python3 check_feeds.py              # quita o corrige los feeds que fallen
python3 run.py                      # primera ejecución
python3 run.py list                 # ver publicadas, retenidas y rechazadas
```
Cron cada 30 min:
```
*/30 * * * * cd /var/www/gamenews && set -a && . /etc/gamenews.env && set +a && python3 run.py >> run.log 2>&1
```
Nginx: sirve `output_dir` como raíz estática (`root /var/www/gamenews/public; try_files $uri $uri/ =404;`).

## Pruebas offline
`GAMENEWS_MOCK=1` sustituye al LLM. `tests/make_fixtures.py` genera feeds y config de prueba.

## Pendiente (siguiente fase)
- Imágenes: usar portadas de IGDB/RAWG (con su licencia), nunca copiar las de las fuentes.
- Fichas por juego, calendario de lanzamientos, ofertas de Steam, resumen semanal.
- Dominio, Search Console, política de privacidad y página de contacto/correcciones.

## Despliegue automático
Cada push a `main` ejecuta `.github/workflows/deploy.yml`: sincroniza el código a `/var/www/kookyecat.es/`
(sin tocar `data/`, `public/` ni `.env`) y regenera el HTML. Secretos necesarios en GitHub
(Settings → Secrets and variables → Actions): `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`, opcional `VPS_PORT`.
Sin esos secretos el workflow no hace nada.

## Horas punta de la API
Con `avoid_peak: true`, la redacción se pospone en las horas punta de DeepSeek (lun-vie, 01:00-04:00 y 06:00-10:00 UTC; `peak_hours_utc` en config.json). La ingesta y la agrupación siguen funcionando y las historias esperan en cola (ventana de 48 h). Los festivos chinos se tratan como días punta por seguridad.

## Alternativa sin GitHub Actions (el VPS tira del repo)
En el VPS, como root, con el repo clonado en `/var/www/kookyecat.es`:
Las actualizaciones desde GitHub se aplican **a mano**: `cd /var/www/kookyecat.es && deploy/update.sh` (pull, dependencias, regeneración y recarga de Nginx/API si cambiaron). Solo la generación de noticias (`run.py`) está en cron.
Sin claves SSH ni secretos de GitHub: el VPS tira del repo cuando tú lo ordenas.

## Duplicados
Antes y después de redactar se compara cada historia con las publicadas en las últimas `dedupe_hours` (72 h) por palabras de titulares y de la noticia. Si coincide, el cluster queda como `duplicate` y no se publica (`run.py list` muestra con cuál coincide).

## Redactor v2 («writer_v2», activado por defecto)
`writer2.py` redacta con 3 llamadas a DeepSeek en lugar de 2: (1) **hechos** (`model_facts`, por defecto el del redactor): extrae hechos atómicos de las fuentes con una evidencia literal cada uno; los que no están en las fuentes o traen cifras ajenas se descartan; (2) **redacción** con la voz de la web, solo con esos hechos y con contexto propio (`gamectx.py`: IGDB, OpenCritic, ofertas de ITAD, noticias anteriores); la extensión (130-450 palabras) depende de cuántos hechos haya; (3) **verificación** de cada afirmación contra la lista de hechos.
- `fulltext.py` descarga el texto completo de hasta `fulltext_per_story` fuentes (respeta robots.txt; solo como material interno; se guarda en `articles.full`). Si falla, se usa el resumen del RSS.
- **«Lo que pensamos»** (`stories.opinion`): 2-3 frases en primera persona del plural, tono de gamer veterano con humor seco; critica precios solo si hay dato de precio. Reglas deterministas en `writer2.opinion_problems` (sin cifras nuevas, sin «lo hemos jugado», sin insultos). Si no pasa, la noticia se publica sin el bloque.
- Si el v2 falla y `writer_v2_fallback` es true, se usa el redactor clásico (v1). `stories.wv` guarda con qué versión se escribió cada noticia y `stories.facts` la lista de hechos (auditoría).
- Para volver al sistema antiguo: `"writer_v2": false` en `config.json`. `python3 stats.py` compara v1 y v2 (noticias, palabras medias, rechazos, coste por rol: `facts`, `writer`, `verifier`).
- **Ahorro y calidad sin coste extra:** (a) las comprobaciones deterministas (cifras, intensificadores, citas, «los medios coinciden…») y las reglas de la opinión se ejecutan *antes* del verificador: un borrador que ya falla no paga su verificación (queda anotado como `ahorro:verificador` en `stats.py`); (b) `style.py` quita muletillas («cabe destacar», «en definitiva»…) y arregla espacios y puntuación, sin IA; (c) al redactor se le pasan los arranques recientes de titulares y opiniones para que no los repita; (d) `rank_candidates` (config, por defecto true) redacta antes las historias con fuente oficial, varios dominios y resúmenes con contenido; (e) si el extractor no obtiene al menos 3 hechos verificables la historia se rechaza como «poco material» sin caer al redactor clásico (`"writer_v2_thin_fallback": true` lo permite).
- **Noticias «finas»:** (a) `FILLER_META` (write.py) veta en el v1 y en el v2 las frases de relleno sobre lo que las fuentes no dicen («las guías no detallan…», «habrá que esperar…»): el borrador se reescribe antes de pagar la verificación; (b) las «guías de terceros» («cómo conseguir…», «tutorial», «paso a paso»…) están en `skip_keywords` y se descartan salvo que alguna fuente sea oficial; (c) `python3 run.py thin` lista las noticias publicadas con menos de `thin_min_words` (110) palabras o con relleno, y `python3 run.py thin redo` las retira y devuelve a la cola para reescribirlas con las reglas actuales (o descartarlas).
- Pruebas sin red: `python3 tests/test_writer2.py`.

## Verificación
Dos capas. (1) El verificador (LLM) lista las afirmaciones del texto y titular y da un veredicto por cada una (se admiten paráfrasis y traducción);
las de atribución a medios y las de ausencia («no se detalla…», «las tres fuentes coinciden…») no se verifican. (2) Comprobaciones deterministas en código:
cifras de 2+ dígitos que no estén en las fuentes, citas literales que no aparezcan, intensificadores («notable», «histórico»…) ausentes de las fuentes
y evidencia fabricada. Si algo falla se reescribe hasta 2 veces indicando los problemas; si persiste se rechaza.
`run.py redo SLUG|all` rehace noticias antiguas con las reglas actuales.

## Ajustes tras la primera revisión real
- La evidencia puede ser el nombre del medio (para «según X»); el verificador ya no lista «lo que falta» como error.
- El detector de copia ignora secuencias formadas mayormente por nombres propios y cifras, y exige 10 palabras seguidas (`max_shared_ngram`).
- `max_clusters_per_run` limita cuántas historias se intentan por ejecución (control de gasto).

## Diagnóstico de rechazos
Cada rechazo se guarda completo en `data/rejects.log` (JSON por línea) con la evidencia que dio el verificador. `tail -n 5 data/rejects.log` para ver por qué falla.
Las afirmaciones de ausencia («las fuentes no detallan…») no se verifican y el redactor tiene prohibido escribirlas. La evidencia puede ir en varios fragmentos (cada uno literal).

## Temas de poco valor
`skip_keywords` en config.json: si un tercio o más de los titulares de un grupo contienen alguna de esas palabras (Wordle, guías «how to watch», etc.), el grupo se omite (`skipped` en `run.py list`). Edita la lista a tu gusto.


## Imágenes
Cada noticia necesita al menos `min_images` (2) imágenes y admite hasta `max_images` (3). Se toman del propio feed de cada fuente (media:content, enclosure o `<img>` del resumen), se descargan una vez a `data/images/` como WebP (≤1200 px) y se sirven desde `/media/`. Se descartan imágenes pequeñas (<600×300), logos/iconos y casi-duplicadas. Cada imagen muestra crédito y enlace a su fuente. Si un cluster no llega a 2 imágenes se queda en espera (no se redacta) hasta que otra fuente aporte una. Las noticias ya publicadas sin imágenes se completan automáticamente en la siguiente ejecución. Las imágenes son de sus titulares: si alguien pide retirarlas, `python3 run.py unpublish SLUG`.


## Interacción (reacciones, encuesta, compartir)
- `api.py` (stdlib, 127.0.0.1:8787, SQLite en `data/interact.db`) cuenta reacciones (👍 🔥 😮 😐) y votos de encuesta. Sin cookies ni cuentas; los votos duplicados se evitan con un hash de IP+navegador con sal diaria que se borra a las 48 h. Valida origen, tamaño, slug y opción, y limita 40 peticiones/minuto.
- Cada noticia nueva trae una encuesta de opinión generada por el redactor (`poll`; si no es válida, simplemente no se muestra). Las noticias antiguas solo tienen reacciones y compartir.
- Compartir son enlaces simples (WhatsApp, X, Telegram, Bluesky) y «Copiar enlace». Sin scripts de terceros.
- Si la API cae, el bloque de reacciones/encuesta se oculta y el resto de la web sigue igual.
- Instalación en el VPS (una vez, tras `git pull`): `bash /var/www/kookyecat.es/deploy/install-api.sh` (crea el servicio systemd y añade `include .../deploy/nginx-api.conf;` a los server de kookyecat.es, con copia de seguridad y reversión si `nginx -t` falla).


## SEO, rendimiento y operación (VPS)
- **Estructura:** portada paginada (20 noticias por pantalla, tope duro) en `/` y `/pagina/N/`; secciones `/nintendo/ /playstation/ /xbox/ /pc/ /rumores/` (clasificación por palabras clave; con <3 noticias van en `noindex`); páginas de juego `/juegos/<juego>/` (el redactor devuelve `games`, y solo se aceptan nombres que aparezcan literalmente en el texto; con ≥2 noticias son indexables). Las noticias antiguas no tienen juegos asignados.
- **Marcado:** title/description únicos, canonical, hreflang, robots con `max-image-preview:large`, Open Graph/Twitter con dimensiones, JSON-LD (`Organization`+`WebSite`, `NewsArticle`+`BreadcrumbList`, `CollectionPage`), `sitemap.xml` con imágenes, `news-sitemap.xml` (48 h), RSS con enclosures y 404 propia.
- **Auditoría:** `python3 tests/seo_check.py public` (h1 único, títulos/descripciones, JSON-LD válido, enlaces rotos, sitemaps).
- **Search Console / Bing:** pon `google_site_verification` y/o `bing_site_verification` en `config.json` (el código de la etiqueta meta) y envía `https://kookyecat.es/sitemap.xml` y `news-sitemap.xml`.
- **Nginx:** `deploy/nginx-api.conf` incluye gzip, caché larga para `/media` y CSS versionado, cabeceras de seguridad (incl. CSP y HSTS), 404, la API y `/_stats/`. `update.sh` lo recarga solo si `nginx -t` pasa.
- **Analítica sin cookies:** `deploy/stats.sh` (GoAccess sobre los logs de Nginx, IP anonimizada) → `https://kookyecat.es/_stats/` con usuario/clave.
- **Copias:** `deploy/backup.sh` diario (03:30) en `/var/backups/kookyecat`, 14 días.
- **Vigilancia:** `deploy/healthcheck.sh` cada hora; avisa por `ALERT_EMAIL` o `ALERT_WEBHOOK` (en `/etc/gamenews.env`) si la generación se para, pasan 12 h sin noticias, la API/web caen, el disco supera el 90 % o existe `PAUSE`.
- **Seguridad:** `deploy/harden-check.sh` informa (sin cambiar nada) de SSH, ufw, fail2ban, actualizaciones, permisos de secretos, cabeceras y redirecciones.
- **Instalación de todo lo anterior (una vez):** `bash deploy/install-extras.sh`.

## SEO por noticia (automático)
- **Al redactar**, el modelo devuelve además `seo_title` (35–60 car.) y `meta` (110–155 car.); ambos pasan por el verificador de hechos junto con titular y subtítulo. Si no cumplen la longitud, se usa el titular y el subtítulo (nunca se rechaza una noticia por esto).
- **Slug** corto con palabras clave, sin palabras vacías y cortado en límite de palabra. Las URLs ya publicadas no cambian.
- **Imágenes** con nombre descriptivo (`<slug>-1-<hash>.webp`), alt, dimensiones, crédito y `fetchpriority` en la principal.
- **Enlazado interno automático:** primera mención de cada juego con página propia → `/juegos/<juego>/`; bloque «Más noticias» por juego > sección > recientes; chips de sección y juego.
- **Marcado:** `NewsArticle` con `about` (VideoGame), `articleSection`, `keywords`, `wordCount`; `BreadcrumbList`; `article:section` y `article:tag`.
- **IndexNow** (Bing, Yandex, Seznam, Naver): cada noticia nueva se notifica sola al publicarse; la clave se crea en `data/indexnow.key` y se publica como `/<clave>.txt`. Se desactiva con `"indexnow": false`. Google se alimenta del sitemap y del `news-sitemap.xml`.
- **Control de calidad:** `python3 run.py seo` lista las noticias con avisos (title/description, imágenes, texto corto) y `python3 tests/seo_check.py public` audita el HTML generado.

## Aspecto e interactividad (portada y noticias)
- **Hero** tipográfico «Kookye Cat Games» (sin vídeo) con el `h1` como subtítulo.
- **Tarjetas** con miniatura, tiempo de lectura, «hace X» (JS) y etiqueta de plataforma con color (Nintendo, PlayStation, Xbox, PC; rumor en ámbar).
- **Pestañas de filtro** en la portada (`assets/js/site.js`): filtran al instante; sin JS son enlaces a cada sección.
- **Buscador** `/buscar/` (noindex) sobre `search.json` estático (título, dek, juegos y plataformas, sin acentos). `WebSite` con `SearchAction`.
- **Modo claro/oscuro** con interruptor (se recuerda en localStorage; oscuro por defecto).
- **Noticia:** barra de progreso de lectura, botón «Compartir…» nativo (si el navegador lo soporta), tarjeta «Lo siguiente» y botón de subir.
- **Reacciones:** contador destacado y animación al pulsar; la encuesta resalta la opción líder.
- **Aviso de noticias nuevas:** la portada consulta `latest.json` cada 3 min (sin caché) y ofrece actualizar.
- Mascota en el estado vacío y en la 404.

## Pulido visual (v2)
- **Imágenes:** filtro de imágenes «pobres» (planas, casi negras o casi blancas) en `images.fetch`; recorte alineado hacia arriba; color de carga por imagen; miniaturas de 640 px con `srcset` (`<slug>-<n>-<hash>-640.webp`).
- **Portada:** hero compacto (sin barra inferior), noticia destacada con el titular sobre la imagen, «Lo más votado» como banda de tarjetas con número grande.
- **Imagen social automática** por noticia (`/og/<slug>-<hash>.jpg`, 1200×630) generada con Pillow a partir de la primera foto, el titular (Archivo 800 en `assets/src/archivo-800.ttf`), plataforma y marca. Se usa en `og:image`/`twitter:image` y se regenera si cambia el titular o la foto.
- Tipografía del artículo (columna de ~66 caracteres, primer párrafo destacado), colores de plataforma más sobrios y animación de entrada de tarjetas (desactivada con «reducir movimiento»).

## El Duelo del Gato (formato de debate de la web)
- Cada noticia nueva lleva un **duelo**: una pregunta de opinión con dos posturas enfrentadas y un argumento breve por bando (`poll` = `{question, options:[A,B], args:[a,b]}`). El lector elige bando y ve el reparto en %; puede retar a un amigo por WhatsApp/X.
- Reutiliza la API de encuestas (`/api/n/<slug>/vote`), sin cambios de base de datos. Si los argumentos no pasan los filtros (longitud, cifras que no estén en el texto, posturas idénticas) o la noticia no admite debate, queda como encuesta simple.
- La portada muestra «El Duelo del día» (el duelo más reciente) y las tarjetas con duelo llevan la etiqueta «Duelo».
- `backfill_polls` genera duelos para noticias publicadas sin encuesta; las encuestas simples ya existentes se mantienen para no perder sus votos.

## Marcador de bandos y predicción de rumores
- **Marcador de bandos** (portada): cada reacción y voto de los lectores suma a las plataformas de su noticia (Nintendo, PlayStation, Xbox, PC; los rumores no cuentan como plataforma). Se calcula en cada regeneración leyendo `data/interact.db` y solo aparece cuando hay votos.
- **Predicción del lector:** los rumores nuevos (y los rumores sin encuesta) llevan «¿Se cumplirá este rumor?» con Sí / No / Ya veremos, sin LLM. Cuando se sabe el desenlace: `python3 run.py resolve SLUG si|no` (confirmado / desmentido). La noticia muestra el resultado, resalta la respuesta acertada, cierra el voto y la etiqueta pasa a «Rumor confirmado/desmentido». `python3 run.py rumores` lista los pendientes; `unresolve SLUG` lo deshace. Nueva columna `stories.outcome` (migración automática).

## Mejor desarrolladora (`/mejor-desarrolladora/`)

Votación de 1 a 10 a las 20 desarrolladoras de `devs.json`, accesible desde el menú hamburguesa, la portada y el pie.

- **Un voto por IP y desarrolladora** (se pueden votar las 20). La API guarda `HMAC-SHA256(IP)` con una clave propia (`data/api.devkey`, 0600), nunca la IP; el voto no se puede cambiar. Detrás de Cloudflare habría que leer `CF-Connecting-IP`. Si varias personas comparten IP (CGNAT, oficina) cuenta el primer voto.
- **Ranking**: media bayesiana (los pocos votos tiran hacia la media global) y podio con las 3 primeras.
- **Logos**: por defecto son emblemas con monograma generados por CSS. Para usar el logo oficial, copia `assets/devs/<slug>.svg|webp|png|jpg` (slug = el de `devs.json`) y vuelve a publicar; se detecta solo.
- Añadir/quitar desarrolladoras: editar `devs.json` (la API lo relee sola) y `deploy/update.sh`.
- Endpoints: `GET /api/devs`, `POST /api/devs/vote {"dev","score"}`.

## Secciones automáticas sin IA
- **Steam** (`steam.py`): `run.py` descarga cada ≤3 h `featuredcategories` de Steam (sin clave) a `data/steam.json` y `publish.py` genera `/ofertas-steam/`, `/mas-vendidos-steam/` y `/proximos-lanzamientos-steam/` con plantilla de texto + tabla (solo texto, sin imágenes de Steam). Si Steam no responde se conserva el último dato; con menos de 3 elementos la página sale `noindex`. Comprobación: `python3 -c "import steam,json;from db import load_config;steam.refresh(load_config(),force=True)"`.
- **Estudios** (`/estudios/<slug>/`): una página por desarrolladora de `devs.json` que tenga noticias (busca su nombre o sus juegos en titular/entradilla); sin noticias no se crea ni entra en el sitemap.
- **Imagen del podio**: `/og/ranking-<hash>.jpg` se regenera al publicar con el top 3 real (media ponderada, `data/interact.db`) y es la imagen social de `/mejor-desarrolladora/`; botón «Compartir el ranking».
- **Encuestas y duelos**: ahora un voto por IP y encuesta, permanente (HMAC de la IP en la tabla `pvotes`; las reacciones siguen siendo alternables).

## Afiliación
`config.json → affiliates` (`instant_gaming`: parámetro `igr`; `amazon_tag`: etiqueta de asociado). Con ellos, `publish.py` añade botones «Comprar» (Instant Gaming y Amazon, enlaces de búsqueda con `rel="sponsored nofollow"`) en las filas de las páginas de Steam y una caja en cada página de juego, con el aviso de afiliado (también en el aviso legal, con la frase que exige Amazon). Para quitarla, borrar la clave `affiliates`.

## Rankings, efemérides y pendientes
- `rankings.json`: rankings votables adicionales (sagas, consolas); el de desarrolladoras sale de `devs.json`. Cada uno genera `/<path>/` (p. ej. `/mejor-saga/`), su API `/api/rank/<id>` (votos en la misma tabla con clave `<id>:<slug>`) y su imagen de podio. Para crear otro: añadir un bloque a `rankings.json` (ids/slug únicos) y desplegar.
- `efemerides.json` → `/hoy-en-la-historia/` (sin IA, el «hoy» se actualiza en cada publicación).
- Backlog y pendientes: `PENDIENTES.md`.

## IGDB (calendario y fichas)
`igdb.py` usa `IGDB_CLIENT_ID` e `IGDB_CLIENT_SECRET` de `/etc/gamenews.env` (app «Confidencial» en dev.twitch.tv). Cada 12 h guarda en `data/igdb.json` los juegos con fecha en los próximos 75 días y expectación (`hypes ≥ 3`) → `/calendario-lanzamientos/`; y consulta (máx. 8 por ejecución, caché 30 días en `data/igdb_games.json`) la ficha de los juegos citados en las noticias → bloque de datos en `/juegos/<slug>/` (la página pasa a indexarse). Solo se usan datos factuales; sin portadas ni resúmenes de IGDB. Atribución «Datos de IGDB.com» en pantalla. Probar: `set -a; . /etc/gamenews.env; set +a; venv/bin/python -c "import igdb;from db import load_config;igdb.refresh(load_config(),force=True)"`.

### Fichas y calendario mensual
- Cada juego del calendario IGDB tiene ficha en `/juegos/<slug>/`. Si tiene ≥ 2 noticias es la página de juego normal (indexable); si no, es una ficha con datos factuales, `noindex,follow` y fuera del sitemap.
- Las fichas llevan título/descripción únicos, JSON-LD `VideoGame` + `BreadcrumbList`, juegos relacionados (mismo estudio o género) y enlace al calendario.
- `/calendario-lanzamientos/` incluye al final un calendario mensual (HTML completo en servidor; `site.js` muestra un mes cada vez con flechas). En móvil se convierte en lista por días.

### APIs gratuitas (sin IA): juegos gratis, free to play, Twitch y jugadores de Steam
- `freeapis.py` guarda todo en `data/free.json`; cada fuente se refresca por separado y conserva su último dato bueno: Epic Games Store (3 h), GamerPower (3 h), FreeToGame (24 h), Twitch Helix (25 min, usa `IGDB_CLIENT_ID/SECRET`) y jugadores en Steam (1 h, `GetNumberOfCurrentPlayers`, sobre los juegos de `steam.json`).
- Páginas: `/juegos-gratis/`, `/juegos-free-to-play/`, `/twitch-mas-vistos/`, `/jugadores-steam-ahora/`. Solo aparecen en el menú y el sitemap si hay datos suficientes; si no, `noindex`.
- Atribución: enlace a GamerPower y FreeToGame en sus páginas; marcas de Twitch y Valve en las notas.
- **Prime Gaming:** Amazon no tiene API pública del catálogo y GamerPower no lo cubre. La lista va a mano en `prime.json` (nombre, tienda de canje, fecha de fin); los caducados se ocultan solos. Hay que actualizarla una vez al mes.

### OpenCritic (vía RapidAPI)
- `opencritic.py` (clave en `/etc/gamenews.env` → `OPENCRITIC_RAPIDAPI_KEY`; opcional `OPENCRITIC_RAPIDAPI_HOST` y `OPENCRITIC_MAX_CALLS_DAY`, 20 por defecto). Guarda en `data/opencritic.json` las listas «populares» y «recién lanzados» (cada 12 h) y busca por nombre los juegos de las últimas noticias (máx. 3 por ejecución, caché de 30 días). Un 401/403/429 detiene las llamadas hasta el día siguiente.
- Muestra la nota en las fichas (cuadro «Nota de la crítica») y en la página `/mejor-valorados-critica/`.

## Lanzamientos, resumen semanal, clics y estadísticas
- `/lanzamientos-esta-semana/` y `/lanzamientos/<mes>-<año>/`: se generan solos desde el calendario de IGDB; `data/cal_hist.json` conserva los meses pasados (archivo). Solo se indexan con ≥3 juegos.
- Fichas de juego: botón «Añadir al calendario» (`/juegos/<slug>/lanzamiento.ics`).
- `/resumen-semanal/`: noticias más votadas de 7 días (sin IA).
- Clics de compra: `POST /api/c` guarda solo (día, página, tienda) en `interact.db` (tabla `aff`), sin datos del visitante.
- `python3 stats.py`: noticias, coste de IA (`data/llm_usage.jsonl`), frescura de datos y clics. `python3 stats.py review 5`: muestra aleatoria para revisar a mano cada semana (anti «contenido a escala»).

## Mínimos históricos, «Lo quiero», FAQ y parches
- `/minimos-historicos/`: ofertas de PC que están en su mínimo histórico (IsThereAnyDeal). Necesita `ITAD_API_KEY` en `/etc/gamenews.env` (clave gratuita en isthereanydeal.com/apps). Se guarda en `data/deals.json`; si el formato cambiara: `venv/bin/python itad.py test`.
- Fichas de juego: botón «Lo quiero» (un voto por persona, `POST /api/w/<slug>`), cuenta atrás en lenguaje natural y preguntas frecuentes (con FAQPage). `/mas-esperados/` ordena los próximos lanzamientos por votos (se indexa con ≥5 juegos votados).
- Páginas de estudio: próximos lanzamientos (IGDB) y nota media de la crítica (OpenCritic) de sus juegos.
- Parches: feeds oficiales de Steam News de 6 juegos en `feeds.json` (fuente oficial → se publica con una sola fuente). Para quitar alguno, bórralo de `feeds.json`.
- `healthcheck.sh` avisa si algún `data/*.json` lleva más de 48 h sin actualizarse.

## Newsletter (MailerLite)
- El formulario aparece en el pie de todas las páginas solo si `config.json → newsletter_action` contiene la URL de acción de un formulario incrustado de MailerLite (`https://assets.mailerlite.com/jsonp/<cuenta>/forms/<formulario>/subscribe`).
- Tras suscribirse, MailerLite redirige a `/gracias-newsletter/` (noindex). La política de privacidad añade sola el apartado de newsletter cuando está activa.
- La CSP de `deploy/nginx-api.conf` permite enviar formularios a `assets.mailerlite.com` (`update.sh` recarga Nginx al cambiar ese archivo).
- **Modo API (más sencillo, sin copiar HTML):** `config.json → "newsletter": true` y en `/etc/gamenews.env` `MAILERLITE_API_KEY=<token>` (MailerLite → Integraciones → API) y, opcional, `MAILERLITE_GROUP_ID=<id del grupo>`. El formulario del pie envía el correo a `POST /api/s` y la API lo da de alta en MailerLite; no se guarda nada en el servidor. `update.sh` reinicia la API al cambiar `api.py`.
- **Envío semanal automático (`newsletter.py`):** genera un correo con el estilo de la web (HTML apto para email: titular con imagen, 6 noticias, lanzamientos de la semana y mínimos históricos) y lo envía por la API de MailerLite. `python newsletter.py preview` crea `/email/semana.html` para revisarlo. `python newsletter.py send` lo envía (una vez por semana). **Requiere un plan de pago de MailerLite** (en el gratuito la API no envía) y en `/etc/gamenews.env`: `MAILERLITE_API_KEY`, `MAILERLITE_FROM` (correo verificado en MailerLite) y, opcional, `MAILERLITE_FROM_NAME`, `MAILERLITE_GROUP_ID`. Cron sugerido (lunes 09:00): `0 9 * * 1 cd /var/www/kookyecat.es && set -a && . /etc/gamenews.env && set +a && venv/bin/python newsletter.py send >> newsletter.log 2>&1`.
- **Modo gratuito automático:** el cron de los viernes (14:00 y 15:00 UTC; el script solo actúa a las 16:00 de Madrid) ejecuta `newsletter.py weekly`, que deja listo el correo y avisa por `ALERT_WEBHOOK` (p. ej. ntfy.sh) o `ALERT_EMAIL`. Abre `/email/copiar.html`, pulsa «Copiar HTML» y pégalo en una campaña «HTML personalizado» de MailerLite. Línea de cron: `0 14,15 * * 5 cd /var/www/kookyecat.es && set -a && . /etc/gamenews.env && set +a && venv/bin/python newsletter.py weekly --hour 16 >> newsletter.log 2>&1`.

## Comentarios (Remark42)
- Remark42 propio en `comentarios.<dominio>` (Docker + Nginx, datos en `/var/lib/remark42`, configuración y claves en `/etc/remark42.env`). Instalación: `deploy/install-remark42.sh`. Login con Google y Discord, sin comentarios anónimos, sin publicidad ni analítica.
- Se activa o desactiva con `python3 run.py comments on|off|status` (crea o borra `data/comments.on`; también vale `"comments": {"enabled": true}` en config.json). El widget (`assets/js/comments.js`) carga siempre en cada noticia; el script se pide al acercarse a la sección.
- La CSP de `deploy/nginx-api.conf` permite scripts, marcos, imágenes y conexiones a `https://comentarios.kookyecat.es`.
- Las páginas legales (privacidad, cookies, aviso legal) cambian solas cuando los comentarios están activos. Solo hay cookies técnicas (JWT y XSRF-TOKEN, exentas de consentimiento), así que no hay banner.
