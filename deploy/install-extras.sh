#!/usr/bin/env bash
# Instala: copias diarias, vigilancia horaria y analítica sin cookies. Idempotente. Ejecutar como root tras `git pull`.
set -euo pipefail
SITE=/var/www/kookyecat.es
chmod +x "$SITE"/deploy/*.sh
"$SITE/venv/bin/pip" install -q -r "$SITE/requirements.txt"
cd "$SITE" && git branch --set-upstream-to=origin/main main >/dev/null 2>&1 || true
apt-get update -qq && apt-get install -y -qq goaccess sqlite3 openssl >/dev/null
# clave de las estadísticas (solo la primera vez)
if [ ! -f /etc/nginx/kookyecat-stats.htpasswd ]; then
  PASS=$(openssl rand -base64 18 | tr -d '/+=' | cut -c1-16)
  printf 'kookye:%s\n' "$(openssl passwd -6 "$PASS")" > /etc/nginx/kookyecat-stats.htpasswd
  chmod 640 /etc/nginx/kookyecat-stats.htpasswd; chgrp www-data /etc/nginx/kookyecat-stats.htpasswd 2>/dev/null || true
  echo "=== Estadísticas: https://kookyecat.es/_stats/  usuario: kookye  clave: $PASS  (guárdala; no se vuelve a mostrar)"
fi
touch /etc/gamenews.env; chmod 600 /etc/gamenews.env
grep -q '^ALERT_EMAIL=' /etc/gamenews.env || echo '# ALERT_EMAIL=tu@correo.es      # y/o ALERT_WEBHOOK=https://ntfy.sh/tu-canal' >> /etc/gamenews.env
CRON=$(crontab -l 2>/dev/null | grep -v -e 'deploy/backup.sh' -e 'deploy/healthcheck.sh' -e 'deploy/stats.sh' -e 'newsletter.py' || true)
printf '%s\n%s\n%s\n%s\n%s\n' "$CRON" \
  "0 14,15 * * 5 cd $SITE && set -a && . /etc/gamenews.env && set +a && venv/bin/python newsletter.py weekly --hour 16 >> $SITE/newsletter.log 2>&1" \
  "30 3 * * * $SITE/deploy/backup.sh >> $SITE/backup.log 2>&1" \
  "17 * * * * $SITE/deploy/healthcheck.sh >> $SITE/health.log 2>&1" \
  "*/30 * * * * $SITE/deploy/stats.sh >> $SITE/stats.log 2>&1" | crontab -
"$SITE/deploy/backup.sh" || true
"$SITE/deploy/stats.sh" || echo "(stats.sh: aún sin logs suficientes; se reintentará solo)"
bash "$SITE/deploy/install-api.sh"
echo "Listo. Comprueba la seguridad con: bash $SITE/deploy/harden-check.sh"
