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
