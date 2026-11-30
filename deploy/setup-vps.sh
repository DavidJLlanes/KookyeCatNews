#!/usr/bin/env bash
# Ejecutar UNA vez en el VPS como root:  bash setup-vps.sh
set -euo pipefail
SITE=/var/www/kookyecat.es
DEPLOY_USER=${DEPLOY_USER:-deploy}

id "$DEPLOY_USER" &>/dev/null || adduser --disabled-password --gecos "" "$DEPLOY_USER"
mkdir -p "$SITE"/{public,data}
chown -R "$DEPLOY_USER":"$DEPLOY_USER" "$SITE"

apt-get update -qq && apt-get install -y -qq python3-venv rsync
sudo -u "$DEPLOY_USER" python3 -m venv "$SITE/venv"
sudo -u "$DEPLOY_USER" "$SITE/venv/bin/pip" install -q feedparser anthropic

# Clave de API: edítala después. Solo la lee el usuario deploy.
if [ ! -f /etc/gamenews.env ]; then
  echo "ANTHROPIC_API_KEY=PON_AQUI_TU_CLAVE" > /etc/gamenews.env
  chown "$DEPLOY_USER":"$DEPLOY_USER" /etc/gamenews.env && chmod 600 /etc/gamenews.env
fi

# Cron cada 30 min como usuario deploy
CRON="*/30 * * * * cd $SITE && set -a && . /etc/gamenews.env && set +a && venv/bin/python run.py >> run.log 2>&1"
( sudo -u "$DEPLOY_USER" crontab -l 2>/dev/null | grep -v 'gamenews.env' ; echo "$CRON" ) | sudo -u "$DEPLOY_USER" crontab -

echo "Hecho. Falta: 1) clave en /etc/gamenews.env  2) vhost Nginx (deploy/nginx.conf)  3) clave SSH de deploy en ~$DEPLOY_USER/.ssh/authorized_keys"
