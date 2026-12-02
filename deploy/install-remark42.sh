#!/usr/bin/env bash
# Instala Remark42 (comentarios) en Docker, detrás de Nginx, en comentarios.<dominio> con HTTPS. Idempotente. Ejecutar como root.
# Pide por teclado las claves de Google y de Discord (no se muestran ni se guardan en el repositorio: van a /etc/remark42.env).
# Antes: crea el registro DNS A de comentarios.<dominio> hacia la IP de este servidor.
set -euo pipefail
DOM=${DOM:-kookyecat.es}; HOST=comentarios.$DOM
ENVF=/etc/remark42.env; DATA=/var/lib/remark42
EMAIL=${EMAIL:-$(python3 -c "import json;print(json.load(open('/var/www/kookyecat.es/config.json'))['legal']['email'])" 2>/dev/null || true)}
[ -n "$EMAIL" ] || { echo "Indica un correo: EMAIL=tu@correo $0"; exit 1; }
getent hosts "$HOST" >/dev/null || { echo "$HOST no resuelve todavía. Crea el registro DNS A hacia este servidor y vuelve a ejecutar."; exit 1; }

command -v docker >/dev/null || { apt-get update -qq && apt-get install -y -qq docker.io; }
systemctl enable --now docker >/dev/null 2>&1 || true
mkdir -p "$DATA"

if [ ! -f "$ENVF" ]; then
  ( umask 077; cat > "$ENVF" <<ENV
REMARK_URL=https://$HOST
SITE=kookyecat
SECRET=$(openssl rand -hex 32)
AUTH_ANON=false
ALLOWED_HOSTS=$DOM
ADMIN_SHARED_EMAIL=$EMAIL
MAX_COMMENT_SIZE=1500
EDIT_TIME=10m
MAX_BACKUP_FILES=10
AUTH_GOOGLE_CID=
AUTH_GOOGLE_CSEC=
AUTH_DISCORD_CID=
AUTH_DISCORD_CSEC=
ADMIN_SHARED_ID=
ENV
  )
  echo "Creado $ENVF"
fi
chmod 600 "$ENVF"

setv() { local f; f=$(mktemp); grep -v "^$1=" "$ENVF" > "$f" || true; echo "$1=$2" >> "$f"; install -m 600 "$f" "$ENVF"; rm -f "$f"; }
getv() { grep "^$1=" "$ENVF" | head -1 | cut -d= -f2-; }
ask() {  # ask VARIABLE "texto" secreto(1/0)
  [ -z "$(getv "$1")" ] || return 0
  [ -t 0 ] || return 0
  local v
  if [ "$3" = 1 ]; then read -rsp "$2 (Enter para omitir): " v; echo; else read -rp "$2 (Enter para omitir): " v; fi
  [ -z "$v" ] || setv "$1" "$v"
}
echo "URI de redirección que debes registrar en cada proveedor:"
echo "  Google:  https://$HOST/auth/google/callback"
echo "  Discord: https://$HOST/auth/discord/callback"
ask AUTH_GOOGLE_CID  "Google: ID de cliente" 0
ask AUTH_GOOGLE_CSEC "Google: secreto de cliente" 1
ask AUTH_DISCORD_CID  "Discord: Client ID" 0
ask AUTH_DISCORD_CSEC "Discord: Client Secret" 1

# Nginx (HTTP primero; certbot añade el HTTPS)
CONF=/etc/nginx/conf.d/$HOST.conf
if [ ! -f "$CONF" ]; then
  cat > "$CONF" <<'NGX'
server {
    listen 80;
    server_name HOSTNAME;
    client_max_body_size 5m;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGX
  sed -i "s/HOSTNAME/$HOST/" "$CONF"
fi
nginx -t && systemctl reload nginx
command -v certbot >/dev/null || apt-get install -y -qq certbot python3-certbot-nginx
grep -q "ssl_certificate" "$CONF" || certbot --nginx -d "$HOST" --non-interactive --agree-tos -m "$EMAIL" --redirect
nginx -t && systemctl reload nginx

# Remark42 (el contenedor se recrea; los datos viven en $DATA)
docker pull -q umputun/remark42:latest >/dev/null
docker rm -f remark42 >/dev/null 2>&1 || true
docker run -d --name remark42 --restart unless-stopped --env-file "$ENVF" -p 127.0.0.1:8080:8080 -v "$DATA":/srv/var umputun/remark42:latest >/dev/null
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -fsS http://127.0.0.1:8080/ping >/dev/null 2>&1 && break; sleep 2
done
curl -fsS "https://$HOST/ping" && echo " <- Remark42 responde en https://$HOST"
echo "Siguiente: cd /var/www/kookyecat.es && set -a && . /etc/gamenews.env && set +a && venv/bin/python run.py comments on"
