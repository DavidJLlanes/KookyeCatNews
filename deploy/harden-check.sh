#!/usr/bin/env bash
# Informe de seguridad del VPS. SOLO LEE: no cambia nada. Ejecutar como root.
ok(){ echo "  [OK]    $*"; }; warn(){ echo "  [REVISAR] $*"; }
echo "== SSH"
SSHD=$(sshd -T 2>/dev/null)
echo "$SSHD" | grep -qi '^permitrootlogin \(no\|prohibit-password\|without-password\)' && ok "root solo con clave" || warn "PermitRootLogin permite contraseña de root (usa clave SSH y PermitRootLogin prohibit-password)"
echo "$SSHD" | grep -qi '^passwordauthentication no' && ok "acceso por contraseña desactivado" || warn "PasswordAuthentication está activo (usa solo claves SSH)"
echo "== Cortafuegos"
if command -v ufw >/dev/null && ufw status | grep -q active; then ok "ufw activo"; else warn "ufw no está activo (permite solo 22, 80, 443)"; fi
echo "== Intrusiones"
systemctl is-active --quiet fail2ban && ok "fail2ban activo" || warn "fail2ban no está activo (apt install fail2ban)"
echo "== Actualizaciones"
dpkg -s unattended-upgrades >/dev/null 2>&1 && ok "unattended-upgrades instalado" || warn "sin actualizaciones de seguridad automáticas (apt install unattended-upgrades)"
[ -f /var/run/reboot-required ] && warn "hay un reinicio pendiente" || ok "sin reinicio pendiente"
echo "== Secretos"
P=$(stat -c %a /etc/gamenews.env 2>/dev/null); [ "$P" = "600" ] && ok "/etc/gamenews.env con permisos 600" || warn "/etc/gamenews.env permisos '$P' (chmod 600)"
grep -q PON_AQUI /etc/gamenews.env 2>/dev/null && warn "/etc/gamenews.env aún tiene la clave de ejemplo"
echo "== Nginx"
for h in "X-Content-Type-Options" "Strict-Transport-Security" "Content-Security-Policy" "Referrer-Policy"; do
  curl -sI -m 10 https://kookyecat.es/ | grep -qi "^$h" && ok "cabecera $h" || warn "falta cabecera $h (ejecuta deploy/install-api.sh)"
done
curl -sI -m 10 http://kookyecat.es/ | grep -qi '^location: https' && ok "HTTP redirige a HTTPS" || warn "HTTP no redirige a HTTPS"
curl -sI -m 10 https://www.kookyecat.es/ | grep -qi '^location: https://kookyecat.es' && ok "www redirige al dominio sin www" || warn "www no redirige a kookyecat.es (duplicarías contenido; añade un 301 en Nginx)"
echo "== Copias"
ls -d /var/backups/kookyecat/* >/dev/null 2>&1 && ok "hay copias en /var/backups/kookyecat ($(ls /var/backups/kookyecat | tail -1))" || warn "aún no hay copias (deploy/backup.sh)"
