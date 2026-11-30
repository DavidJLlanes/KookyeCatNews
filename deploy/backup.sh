#!/usr/bin/env bash
# Copia diaria de la base de datos, interacciones, imágenes y configuración. Conserva 14 días. Cron: 03:30.
set -euo pipefail
SITE=/var/www/kookyecat.es; DEST=/var/backups/kookyecat; D=$(date +%F)
mkdir -p "$DEST/$D"; chmod 700 "$DEST"
python3 - "$SITE/data" "$DEST/$D" <<'PY'
import os, sqlite3, sys
src, dst = sys.argv[1:3]
for name in ("gamenews.db", "interact.db"):
    p = os.path.join(src, name)
    if os.path.exists(p):
        s = sqlite3.connect(p); d = sqlite3.connect(os.path.join(dst, name)); s.backup(d); d.close(); s.close()
PY
tar -czf "$DEST/$D/images-config.tgz" -C "$SITE" data/images config.json feeds.json 2>/dev/null || true
find "$DEST" -mindepth 1 -maxdepth 1 -type d -mtime +14 -exec rm -rf {} +
echo "$(date -Is) backup $D ok ($(du -sh "$DEST/$D" | cut -f1))"
