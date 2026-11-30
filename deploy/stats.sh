#!/usr/bin/env bash
# Analítica SIN cookies ni JavaScript: informe de GoAccess a partir de los logs de Nginx, con IPs anonimizadas.
# Se publica en https://kookyecat.es/_stats/ protegido con usuario y clave. Cron: cada 30 min.
set -euo pipefail
OUT=/var/www/kookyecat.es/private
mkdir -p "$OUT"
LOGS=$(ls /var/log/nginx/*kookyecat*access.log* 2>/dev/null | grep -v '\.gz$' || true)
[ -n "$LOGS" ] || LOGS=/var/log/nginx/access.log
command -v goaccess >/dev/null || { echo "Falta goaccess (apt install goaccess)"; exit 1; }
cat $LOGS 2>/dev/null | goaccess - --log-format=COMBINED --anonymize-ip --ignore-crawlers --no-query-string \
  --exclude-ip=127.0.0.1 --ignore-panel=KEYPHRASES --ignore-status=301 --ignore-status=304 \
  --html-report-title="Kookye Cat Games" -o "$OUT/stats.html" >/dev/null 2>&1
chgrp www-data "$OUT/stats.html" 2>/dev/null || true
chmod 640 "$OUT/stats.html"
