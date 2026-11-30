#!/usr/bin/env bash
# Trae los cambios de GitHub y regenera el HTML solo si hay commits nuevos.
set -euo pipefail
cd /var/www/kookyecat.es
OLD=$(git rev-parse HEAD)
git pull -q --ff-only origin main
NEW=$(git rev-parse HEAD)
if [ "$OLD" != "$NEW" ]; then
  echo "$(date -Is) actualizado $OLD -> $NEW"
  venv/bin/python publish.py
fi
# La API se reinicia si cambió su código
if [ "$OLD" != "$NEW" ] && git diff --name-only "$OLD" "$NEW" | grep -q '^api.py$'; then
  systemctl restart gamenews-api 2>/dev/null || true
fi
