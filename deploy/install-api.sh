#!/usr/bin/env bash
# Instala el servicio de la API (reacciones/encuestas) y engancha /api/ en el Nginx de kookyecat.es.
# Idempotente. Hace copia del archivo de Nginx y revierte si `nginx -t` falla. Ejecutar como root.
set -euo pipefail
SITE=/var/www/kookyecat.es
cp "$SITE/deploy/gamenews-api.service" /etc/systemd/system/gamenews-api.service
systemctl daemon-reload
systemctl enable --now gamenews-api
systemctl restart gamenews-api

INC="include $SITE/deploy/nginx-api.conf;"
FILES=$(grep -RlE 'server_name[^;]*kookyecat\.es' /etc/nginx/sites-enabled /etc/nginx/conf.d /etc/nginx/vhosts 2>/dev/null | sort -u || true)
[ -n "$FILES" ] || { echo "No encuentro el vhost de kookyecat.es en /etc/nginx. Añade a mano dentro del server: $INC"; exit 1; }
for f in $FILES; do
  if grep -qF "nginx-api.conf" "$f"; then echo "$f ya tiene el include"; continue; fi
  BAK="/root/$(basename "$f").bak-api"; cp -L "$f" "$BAK"
  sed -i --follow-symlinks -E "/^[[:space:]]*server_name[^;]*kookyecat\.es[^;]*;[[:space:]]*$/a\\    $INC" "$f"
  if nginx -t 2>/dev/null; then echo "$f actualizado (copia en $BAK)"; else cat "$BAK" > "$f"; echo "nginx -t falló; revertido $f"; nginx -t; exit 1; fi
done
nginx -t && systemctl reload nginx
sleep 1
curl -fsS -o /dev/null -w "API local: HTTP %{http_code}\n" http://127.0.0.1:8787/api/n/x || true
echo "Listo."
