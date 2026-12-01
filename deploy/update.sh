#!/usr/bin/env bash
# Trae los cambios de GitHub y regenera el HTML solo si hay commits nuevos.
set -euo pipefail
cd /var/www/kookyecat.es
OLD=$(git rev-parse HEAD)
git pull -q --ff-only origin main
NEW=$(git rev-parse HEAD)
if [ "$OLD" != "$NEW" ]; then
  echo "$(date -Is) actualizado $OLD -> $NEW"
  # dependencias nuevas (p. ej. pillow)
  if git diff --name-only "$OLD" "$NEW" | grep -q '^requirements.txt$'; then
    venv/bin/pip install -q -r requirements.txt || echo "$(date -Is) pip falló" >&2
  fi
  venv/bin/python -c "import steam;from db import load_config;steam.refresh(load_config())" || true   # datos de Steam si faltan o tienen >3 h
  ( set -a; [ -f /etc/gamenews.env ] && . /etc/gamenews.env; set +a; venv/bin/python -c "import igdb;from db import load_config;igdb.refresh(load_config())" ) || true   # calendario IGDB si hay credenciales
  ( set -a; [ -f /etc/gamenews.env ] && . /etc/gamenews.env; set +a; venv/bin/python -c "import freeapis;from db import load_config;freeapis.refresh(load_config())" ) || true   # juegos gratis, free to play, Twitch y jugadores de Steam
  ( set -a; [ -f /etc/gamenews.env ] && . /etc/gamenews.env; set +a; venv/bin/python -c "import opencritic;from db import load_config;opencritic.refresh(load_config())" ) || true   # notas de OpenCritic (listas; respeta el tope diario)
  ( set -a; [ -f /etc/gamenews.env ] && . /etc/gamenews.env; set +a; venv/bin/python -c "import itad;from db import load_config;itad.refresh(load_config())" ) || true   # mínimos históricos (IsThereAnyDeal, si hay clave)
  venv/bin/python publish.py
fi
# Si cambió la configuración de Nginx de la web, se valida y se recarga (sin tocar nada si nginx -t falla)
if [ "$OLD" != "$NEW" ] && git diff --name-only "$OLD" "$NEW" | grep -q '^deploy/nginx-api.conf$'; then
  nginx -t 2>/dev/null && systemctl reload nginx || echo "$(date -Is) nginx -t falló: no se recarga" >&2
fi
# La API se reinicia si cambió su código
if [ "$OLD" != "$NEW" ] && git diff --name-only "$OLD" "$NEW" | grep -q '^api.py$'; then
  systemctl restart gamenews-api 2>/dev/null || true
fi
