# Pendientes y backlog

## Hecho recientemente
Steam sin IA (ofertas, más vendidos, próximos), estudios, imagen del podio, rankings (desarrolladoras, sagas, consolas), efemérides, afiliación (Instant Gaming y Amazon), voto único por IP en encuestas.

## Redactor v2 (en observación)
- [ ] Revisar las primeras noticias v2 (`python3 stats.py review 5`), ajustar la guía de estilo en `writer2.WRITER2_SYSTEM` y comparar coste/rechazos v1 vs v2 con `python3 stats.py`.
- [ ] Decidir si se amplía `fulltext_per_story` o `fulltext_max_chars` según calidad y coste.

## Contenido (necesitan claves/cuentas o más trabajo)
- [x] Calendario de lanzamientos y fichas de juego con IGDB (código hecho; requiere `IGDB_CLIENT_ID`/`IGDB_CLIENT_SECRET` en `/etc/gamenews.env`).
- [ ] Portadas propias con FLUX desde el PC (prompts por DeepSeek; ilustraciones originales, sin juegos ni personajes reales; etiquetar «generada con IA»).
- [ ] **Ofertas de otras tiendas** (CheapShark, API gratuita) para ampliar las páginas con afiliación.
- [ ] **Duelos propios semanales** sin noticia (lista curada o IA; hay que desacoplar `polls()` de la API de las historias).
- [ ] **Más rankings de lectores**: juegos del año, mejor juego por plataforma, peor lanzamiento (reutilizan `rankings.json`).
- [ ] **Ampliar efemérides** (`efemerides.json`) hasta ~150 fechas.
- [ ] **Más feeds** en `feeds.json` (3DJuegos, Meristation, Xataka Juegos, GamesIndustry.biz, Gematsu, Insider Gaming, blogs oficiales de Ubisoft/Capcom/Bandai Namco).
- [ ] **Formatos con IA**: guías «Todo lo que sabemos de X», resumen semanal de los domingos, artículos de opinión/explicación.
- [ ] Ajustar `max_per_run`/`max_per_day`/`min_domains`/`skip_keywords` si se quiere más volumen (vigilar gasto de DeepSeek).
- [ ] Páginas de estudio: añadir logos oficiales en `assets/devs/<slug>.svg` (y `assets/ranking/<id>/<slug>.svg`).

## Imágenes y derechos
- [ ] Tráilers oficiales de YouTube incrustados (youtube-nocookie, carga al pulsar) e imágenes de la API de Steam.
- [ ] Opción intermedia: imágenes oficiales primero y de otros medios solo como último recurso.

## Operación
- [ ] Search Console y Bing Webmaster (códigos de verificación + `sitemap.xml`).
- [ ] Copia de seguridad diaria de `data/*.db` fuera del VPS (`rclone`).
- [ ] Alertas (`ALERT_EMAIL` o webhook Telegram/Discord).
- [ ] Endurecer SSH (clave, sin root con contraseña, `fail2ban`).
- [ ] Cloudflare delante del dominio (cambiar la API para leer `CF-Connecting-IP`).
- [ ] Borrar del disco las imágenes antiguas no usadas de `data/images/` (si se desea).

## Producto
- [ ] Newsletter semanal (descartado de momento) y comentarios (descartado de momento).
- [ ] Mascota con poses (necesita ilustraciones).
- [ ] Revisar si las cajas de compra en todas las noticias penalizan el SEO; si es así, dejarlas solo en juegos y ofertas.
- [ ] Revisar fiscalidad de las comisiones de afiliación y el plazo de ventas de Amazon.

## Recordar al usuario
- Repasar con David qué otras APIs gratuitas podemos aprovechar (CheapShark, Twitch top streams, YouTube trailers, etc.).

## Cada mes
- Actualizar `prime.json` con los juegos de Prime Gaming del mes (Amazon Luna) y hacer commit + `deploy/update.sh`.

## Revisión semanal (rutina tuya, 5 min)
Ejecuta `python3 stats.py review 5`, abre esas noticias, compáralas con sus fuentes y, si alguna falla, `python3 run.py unpublish <slug>`. Ajusta `PRICES` en stats.py a tus tarifas reales.
