#!/usr/bin/env bash
# Ejecutar UNA vez en el VPS como root:  bash setup-vps.sh
# Por defecto todo corre como root. Para usar otro usuario: DEPLOY_USER=nombre bash setup-vps.sh
set -euo pipefail
SITE=${SITE:-/var/www/kookyecat.es}
DEPLOY_USER=${DEPLOY_USER:-root}

as_user() { if [ "$DEPLOY_USER" = root ]; then "$@"; else sudo -u "$DEPLOY_USER" "$@"; fi; }

if [ "$DEPLOY_USER" != root ]; then
  id "$DEPLOY_USER" &>/dev/null || adduser --disabled-password --gecos "" "$DEPLOY_USER"
fi
mkdir -p "$SITE"/{public,data}
chown -R "$DEPLOY_USER":"$DEPLOY_USER" "$SITE"

apt-get update -qq && apt-get install -y -qq python3-venv git
as_user python3 -m venv "$SITE/venv"
as_user "$SITE/venv/bin/pip" install -q -r "$SITE/requirements.txt"

# Clave de API: edítala después.
if [ ! -f /etc/gamenews.env ]; then
  echo "DEEPSEEK_API_KEY=PON_AQUI_TU_CLAVE" > /etc/gamenews.env
  chown "$DEPLOY_USER":"$DEPLOY_USER" /etc/gamenews.env && chmod 600 /etc/gamenews.env
fi

# Cron: generar contenido cada 30 min y traer cambios de GitHub cada 5 min
GEN="*/30 * * * * cd $SITE && set -a && . /etc/gamenews.env && set +a && venv/bin/python run.py >> run.log 2>&1"
UPD="*/5 * * * * $SITE/deploy/update.sh >> $SITE/update.log 2>&1"
( as_user crontab -l 2>/dev/null | grep -v -e 'gamenews.env' -e 'deploy/update.sh' || true ; echo "$GEN"; echo "$UPD" ) | as_user crontab -

echo "Hecho. Falta: 1) poner la clave en /etc/gamenews.env  2) traer el código con git (ver README)  3) vhost Nginx (deploy/nginx.conf)"
