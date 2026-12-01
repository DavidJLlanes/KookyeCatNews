#!/usr/bin/env bash
# Avisa si algo deja de funcionar: generación parada, sin noticias nuevas, API caída, web caída o disco lleno.
# Avisos: ALERT_EMAIL (necesita `mail`) y/o ALERT_WEBHOOK (URL a la que se envía el texto por POST, p. ej. ntfy.sh/mi-canal),
# definidos en /etc/gamenews.env. Cron: cada hora. Evita repetir el mismo aviso en 6 h.
set -uo pipefail
SITE=/var/www/kookyecat.es
[ -f /etc/gamenews.env ] && . /etc/gamenews.env
PROBLEMS=()
LOG="$SITE/run.log"
if [ -f "$LOG" ]; then
  AGE=$(( $(date +%s) - $(stat -c %Y "$LOG") ))
  [ "$AGE" -gt 5400 ] && PROBLEMS+=("La generación no se ejecuta desde hace $((AGE/60)) min (run.log)")
else PROBLEMS+=("No existe run.log: la generación nunca se ha ejecutado"); fi
if [ -f "$SITE/data/gamenews.db" ]; then
  LAST=$(python3 -c "import sqlite3;print(sqlite3.connect('$SITE/data/gamenews.db').execute(\"select coalesce(max(published_at),0) from stories where status='published'\").fetchone()[0])" 2>/dev/null || echo 0)
  H=$(( ($(date +%s) - ${LAST:-0}) / 3600 ))
  [ "$H" -ge 12 ] && PROBLEMS+=("Llevan $H h sin publicarse noticias nuevas")
fi
# datos externos: si un archivo existe pero lleva más de 48 h sin actualizarse, la sección que lo usa se vaciará
for F in steam.json igdb.json free.json opencritic.json deals.json; do
  [ -f "$SITE/data/$F" ] || continue
  A=$(( ($(date +%s) - $(stat -c %Y "$SITE/data/$F")) / 3600 ))
  [ "$A" -ge 48 ] && PROBLEMS+=("data/$F lleva $A h sin actualizarse (revisa la clave de API o ejecuta deploy/update.sh)")
done
systemctl is-active --quiet gamenews-api || PROBLEMS+=("El servicio gamenews-api no está activo")
CODE=$(curl -s -o /dev/null -m 10 -w '%{http_code}' https://kookyecat.es/ || echo 000)
[ "$CODE" = "200" ] || PROBLEMS+=("https://kookyecat.es/ responde HTTP $CODE")
USE=$(df --output=pcent "$SITE" | tail -1 | tr -dc 0-9)
[ "${USE:-0}" -ge 90 ] && PROBLEMS+=("Disco al ${USE}%")
[ -f "$SITE/PAUSE" ] && PROBLEMS+=("Existe el archivo PAUSE: la generación está en pausa")
[ ${#PROBLEMS[@]} -eq 0 ] && { rm -f /tmp/kookye-health.last; exit 0; }
MSG="Kookye Cat Games — $(date -Is)"$'\n'"$(printf -- '- %s\n' "${PROBLEMS[@]}")"
echo "$MSG" >> "$SITE/health.log"
if [ -f /tmp/kookye-health.last ] && [ "$(cat /tmp/kookye-health.last)" = "$(printf '%s' "${PROBLEMS[*]}" | md5sum)" ] && \
   [ $(( $(date +%s) - $(stat -c %Y /tmp/kookye-health.last) )) -lt 21600 ]; then exit 0; fi
printf '%s' "${PROBLEMS[*]}" | md5sum > /tmp/kookye-health.last
[ -n "${ALERT_EMAIL:-}" ] && command -v mail >/dev/null && echo "$MSG" | mail -s "Kookye Cat Games: aviso" "$ALERT_EMAIL"
[ -n "${ALERT_WEBHOOK:-}" ] && curl -s -m 10 -d "$MSG" "$ALERT_WEBHOOK" >/dev/null
echo "$MSG" >&2
exit 1
